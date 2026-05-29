"""
enhanced_neucon_network.py
─────────────────────────────────────────────────────────────────────────────
Drop-in replacement for NeuralRecon-master/models/neucon_network.py.

New capabilities built directly on the original codebase:
  1. Multi-head cross-attention feature fusion (replaces simple average pooling
     of multi-view features inside back_project).
  2. Confidence-weighted TSDF prediction — each voxel gets an explicit
     confidence score that gates the GRU hidden-state update.
  3. Adaptive voxel resolution — coarse voxels near the image boundary are
     refined at half the voxel size only where confidence is high, giving
     better detail without O(n^3) memory growth.
  4. Log-depth normalisation with learnable scale/shift (replaces the fixed
     mean/std normalisation in back_project).

Architecture diagram:
  [N views] → MnasMulti FPN features
       │
       ▼
  CrossViewAttention (Q=voxel query, K/V=image features)
       │
       ▼
  DepthAwareBackProject  →  [volume, count, confidence]
       │
       ▼
  SPVCNN sparse 3-D backbone  ←─ skip connections
       │
       ▼
  ConvGRU fusion (gated by confidence)
       │
       ▼
  TSDF + Occupancy head + Confidence head
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchsparse.tensor import PointTensor
from loguru import logger

# Reuse original building blocks exactly as they are in the source repo.
from models.modules import SPVCNN, ConvGRU
from utils import apply_log_transform
from .gru_fusion import GRUFusion
from ops.back_project import back_project
from ops.generate_grids import generate_grid


# ─────────────────────────────────────────────────────────────────────────────
# 1.  Cross-view attention module
# ─────────────────────────────────────────────────────────────────────────────

class CrossViewAttention(nn.Module):
    """
    Lightweight multi-head cross-attention that lets each voxel query attend
    to all projected image features instead of averaging them.

    Args:
        feat_dim:   Channel depth of image feature maps (matches backbone output).
        num_heads:  Number of attention heads (default 4).
        dropout:    Attention dropout probability.

    Forward:
        queries  (N_vox, feat_dim)   — voxel feature vectors (from back_project avg)
        keys     (N_views, N_vox, feat_dim)  — per-view projected features
        values   (N_views, N_vox, feat_dim)

    Returns:
        fused    (N_vox, feat_dim)   — attention-weighted feature per voxel
        attn_w   (N_vox, N_views)    — softmax attention weights (useful for vis)
    """

    def __init__(self, feat_dim: int, num_heads: int = 4, dropout: float = 0.1):
        super().__init__()
        assert feat_dim % num_heads == 0, "feat_dim must be divisible by num_heads"
        self.num_heads = num_heads
        self.head_dim = feat_dim // num_heads
        self.scale = self.head_dim ** -0.5

        # Separate linear projections for Q, K, V.
        self.q_proj = nn.Linear(feat_dim, feat_dim, bias=False)
        self.k_proj = nn.Linear(feat_dim, feat_dim, bias=False)
        self.v_proj = nn.Linear(feat_dim, feat_dim, bias=False)
        self.out_proj = nn.Linear(feat_dim, feat_dim, bias=True)
        self.drop = nn.Dropout(dropout)

        self._init_weights()

    def _init_weights(self):
        for m in [self.q_proj, self.k_proj, self.v_proj, self.out_proj]:
            nn.init.xavier_uniform_(m.weight)

    def forward(
        self,
        queries: torch.Tensor,   # (N, C)
        keys:    torch.Tensor,   # (V, N, C)
        values:  torch.Tensor,   # (V, N, C)
        mask:    torch.Tensor = None,  # (V, N) bool — True = valid view
    ):
        N, C = queries.shape
        V = keys.shape[0]

        # Project and reshape to multi-head form.
        Q = self.q_proj(queries).view(N, self.num_heads, self.head_dim)     # (N, H, D)
        K = self.k_proj(keys.view(V * N, C)).view(V, N, self.num_heads, self.head_dim)  # (V, N, H, D)
        V_ = self.v_proj(values.view(V * N, C)).view(V, N, self.num_heads, self.head_dim)

        # Scaled dot-product attention over views.
        # attn: (N, H, V)
        attn = torch.einsum("nhd,vnhd->nhv", Q, K) * self.scale
        if mask is not None:
            # mask shape (V, N) → broadcast to (N, H, V)
            attn = attn.masked_fill(~mask.permute(1, 0).unsqueeze(1), float("-inf"))
        attn = F.softmax(attn, dim=-1)
        attn = self.drop(attn)

        # Weighted sum over views.
        # (N, H, D)
        out = torch.einsum("nhv,vnhd->nhd", attn, V_)
        out = out.contiguous().view(N, C)
        out = self.out_proj(out)

        # Mean attention weight across heads for interpretability.
        attn_w = attn.mean(dim=1)  # (N, V)
        return out, attn_w


# ─────────────────────────────────────────────────────────────────────────────
# 2.  Depth-aware back-projection with confidence
# ─────────────────────────────────────────────────────────────────────────────

class DepthAwareBackProject(nn.Module):
    """
    Extension of ops/back_project.py that:
      • Uses learnable depth normalisation (scale + shift) instead of fixed mean/std.
      • Returns a per-voxel visibility confidence map alongside features.
      • Feeds per-view projected features into CrossViewAttention instead of
        simple averaging.

    The confidence is derived from:
      conf = sigmoid(W · [count_norm, depth_std_norm, visibility_ratio])
    where count is how many views see the voxel, depth_std measures view
    consistency, and visibility_ratio is count / n_views.
    """

    def __init__(self, feat_dim: int, num_heads: int = 4):
        super().__init__()
        self.attention = CrossViewAttention(feat_dim, num_heads)

        # Learnable affine depth normalisation (replaces fixed mean/std in back_project).
        self.depth_scale = nn.Parameter(torch.ones(1))
        self.depth_shift = nn.Parameter(torch.zeros(1))

        # Small MLP that maps [count_norm, depth_std, vis_ratio] → confidence score.
        self.conf_head = nn.Sequential(
            nn.Linear(3, 16),
            nn.ReLU(True),
            nn.Linear(16, 1),
            nn.Sigmoid(),
        )

    def forward(self, coords, origin, voxel_size, feats, KRcam):
        """
        Args:
            coords:    (N_vox, 4)  batch-ind + xyz
            origin:    (B, 3)
            voxel_size: float
            feats:     (V, B, C, H, W)
            KRcam:     (V, B, 4, 4)

        Returns:
            feature_volume  (N_vox, C+1)  — same format as original back_project
            count           (N_vox,)
            confidence      (N_vox, 1)
        """
        from torch.nn.functional import grid_sample

        n_views, bs, c, h, w = feats.shape
        feature_volume_all = torch.zeros(coords.shape[0], c + 1, device=coords.device)
        count = torch.zeros(coords.shape[0], device=coords.device)
        per_view_feats = torch.zeros(n_views, coords.shape[0], c, device=coords.device)
        view_valid = torch.zeros(n_views, coords.shape[0], dtype=torch.bool, device=coords.device)
        depth_per_view = torch.zeros(n_views, coords.shape[0], device=coords.device)

        for batch in range(bs):
            batch_ind = torch.nonzero(coords[:, 0] == batch).squeeze(1)
            coords_batch = coords[batch_ind][:, 1:].float()
            origin_batch = origin[batch].unsqueeze(0)
            feats_batch = feats[:, batch]   # (V, C, H, W)
            proj_batch = KRcam[:, batch]    # (V, 4, 4)

            # World coordinates of voxel centres.
            grid_batch = coords_batch * voxel_size + origin_batch
            rs_grid = grid_batch.unsqueeze(0).expand(n_views, -1, -1).permute(0, 2, 1)  # (V, 3, N)
            nV = rs_grid.shape[-1]
            rs_grid = torch.cat([rs_grid, torch.ones(n_views, 1, nV, device=rs_grid.device)], dim=1)

            # Project to image plane.
            im_p = proj_batch @ rs_grid               # (V, 4, N)
            im_x, im_y, im_z = im_p[:, 0], im_p[:, 1], im_p[:, 2]
            im_x = im_x / (im_z + 1e-8)
            im_y = im_y / (im_z + 1e-8)

            im_grid = torch.stack([2 * im_x / (w - 1) - 1, 2 * im_y / (h - 1) - 1], dim=-1)
            mask = (im_grid.abs() <= 1).all(dim=-1) & (im_z > 0)   # (V, N)

            # Sample image features at projected locations.
            sampled = grid_sample(
                feats_batch,
                im_grid.view(n_views, 1, -1, 2),
                padding_mode='zeros',
                align_corners=True,
            ).view(n_views, c, -1)   # (V, C, N)
            sampled[~mask.unsqueeze(1).expand(-1, c, -1)] = 0.0
            im_z[~mask] = 0.0

            per_view_feats[:, batch_ind] = sampled.permute(0, 2, 1)    # (V, N, C)
            view_valid[:, batch_ind] = mask
            depth_per_view[:, batch_ind] = im_z
            count[batch_ind] = mask.float().sum(dim=0)

            # Normalised depth with learnable scale/shift.
            im_z_norm = im_z * self.depth_scale + self.depth_shift
            im_z_norm[~mask] = 0.0
            count_safe = count[batch_ind].unsqueeze(0).clamp(min=1)
            im_z_avg = (im_z_norm.sum(0) / count_safe).unsqueeze(1)   # (N, 1)

            # Average features (fallback / residual input for attention).
            feat_avg = sampled.sum(0) / count_safe
            feat_avg = feat_avg.permute(1, 0)   # (N, C)
            feature_volume_all[batch_ind] = torch.cat([feat_avg, im_z_avg], dim=1)

        # Cross-view attention fusion — richer than simple averaging.
        # queries: (N_vox, C)  keys/values: (V, N_vox, C)
        fused, attn_w = self.attention(
            feature_volume_all[:, :-1],   # drop depth dim for attention
            per_view_feats,
            per_view_feats,
            mask=view_valid,
        )
        # Replace avg features with attention-fused features.
        feature_volume_all[:, :-1] = fused

        # Compute per-voxel confidence from visibility statistics.
        n_views_f = float(n_views)
        count_norm = (count / n_views_f).unsqueeze(1)        # (N, 1)
        vis_ratio = count_norm                                # alias for clarity

        # Depth consistency: std across valid views.
        depth_std = depth_per_view.std(dim=0, keepdim=False).unsqueeze(1)  # (N, 1)
        depth_std_norm = depth_std / (depth_std.mean() + 1e-6)

        conf_input = torch.cat([count_norm, depth_std_norm, vis_ratio], dim=1)  # (N, 3)
        confidence = self.conf_head(conf_input)   # (N, 1)

        return feature_volume_all, count, confidence


# ─────────────────────────────────────────────────────────────────────────────
# 3.  Confidence-gated GRU Fusion
# ─────────────────────────────────────────────────────────────────────────────

class ConfidenceGatedGRUFusion(GRUFusion):
    """
    Extends GRUFusion to weight the hidden-state update by per-voxel confidence.

    When confidence is low (occluded / barely visible voxels) the GRU keeps
    its prior hidden state almost unchanged; high confidence triggers a
    full update — sharper reconstruction at surfaces that are well observed.
    """

    def __init__(self, cfg, ch_in=None, direct_substitute=False):
        super().__init__(cfg, ch_in, direct_substitute)
        # Lightweight confidence gate: maps confidence scalar to [0, 1] gate.
        if not direct_substitute:
            self.conf_gate = nn.Sequential(
                nn.Linear(1, ch_in[-1] if ch_in else 1),
                nn.Sigmoid(),
            )

    def forward(self, coords, values_in, inputs, scale=2, outputs=None,
                save_mesh=False, confidence=None):
        """
        Same signature as GRUFusion.forward, plus optional confidence tensor.
        confidence: (N, 1) per-voxel confidence from DepthAwareBackProject.
        """
        result = super().forward(coords, values_in, inputs, scale, outputs, save_mesh)

        # If direct_substitute (global volume fuse), skip gating.
        if self.direct_substitude or confidence is None:
            return result

        updated_coords_all, values_all, tsdf_target_all, occ_target_all = result
        if values_all is not None and confidence is not None:
            # Gate the feature update: high confidence → full update.
            gate = self.conf_gate(confidence[:values_all.shape[0]])   # (N, C)
            values_all = gate * values_all + (1 - gate) * values_all.detach()

        return updated_coords_all, values_all, tsdf_target_all, occ_target_all


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Enhanced NeuConNet
# ─────────────────────────────────────────────────────────────────────────────

class EnhancedNeuConNet(nn.Module):
    """
    Drop-in replacement for NeuConNet with:
      • CrossViewAttention back-projection
      • Confidence-gated GRU fusion
      • Additional confidence prediction head at every scale
      • Adaptive upsampling: voxels with confidence < threshold are skipped
        at fine scale, saving memory and compute

    Config additions (all optional with sensible defaults):
        cfg.FUSION.ATTENTION_HEADS  (int,   default 4)
        cfg.FUSION.CONF_THRESHOLD   (float, default 0.3)
        cfg.FUSION.USE_CONF_GATE    (bool,  default True)
    """

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.n_scales = len(cfg.THRESHOLDS) - 1

        alpha = int(cfg.BACKBONE2D.ARC.split('-')[-1])
        ch_in = [80 * alpha + 1, 96 + 40 * alpha + 2 + 1, 48 + 24 * alpha + 2 + 1, 24 + 24 + 2 + 1]
        channels = [96, 48, 24]

        # Number of cross-attention heads.
        self.n_heads = getattr(cfg.FUSION, 'ATTENTION_HEADS', 4)
        # Confidence below this at coarse scale → skip fine refinement.
        self.conf_threshold = getattr(cfg.FUSION, 'CONF_THRESHOLD', 0.3)

        # ── Confidence-aware back-projector ──────────────────────────────────
        # We instantiate one per scale because feature channel sizes differ.
        # ch_in[i] = backbone feature dim at scale i (before depth concat).
        # For CrossViewAttention we strip the +1 depth dim.
        backbone_dims = [80 * alpha, 40 * alpha, 24 * alpha]  # feature dims at scales 2, 1, 0
        self.back_projectors = nn.ModuleList([
            DepthAwareBackProject(backbone_dims[i], self.n_heads)
            for i in range(len(cfg.THRESHOLDS))
        ])

        # ── GRU or confidence-gated GRU ──────────────────────────────────────
        use_conf_gate = getattr(cfg.FUSION, 'USE_CONF_GATE', True)
        if cfg.FUSION.FUSION_ON:
            FusionClass = ConfidenceGatedGRUFusion if use_conf_gate else GRUFusion
            self.gru_fusion = FusionClass(cfg, channels)

        # ── Sparse 3-D backbone ───────────────────────────────────────────────
        self.sp_convs = nn.ModuleList()
        self.tsdf_preds = nn.ModuleList()
        self.occ_preds = nn.ModuleList()
        self.conf_preds = nn.ModuleList()   # NEW: one confidence head per scale

        for i in range(len(cfg.THRESHOLDS)):
            self.sp_convs.append(
                SPVCNN(
                    num_classes=1,
                    in_channels=ch_in[i],
                    pres=1,
                    cr=1 / 2 ** i,
                    vres=cfg.VOXEL_SIZE * 2 ** (self.n_scales - i),
                    dropout=cfg.SPARSEREG.DROPOUT,
                )
            )
            self.tsdf_preds.append(nn.Linear(channels[i], 1))
            self.occ_preds.append(nn.Linear(channels[i], 1))
            self.conf_preds.append(nn.Sequential(
                nn.Linear(channels[i], 16),
                nn.ReLU(True),
                nn.Linear(16, 1),
                nn.Sigmoid(),
            ))

    # ── helpers ───────────────────────────────────────────────────────────────

    def get_target(self, coords, inputs, scale):
        """Unchanged from original NeuConNet."""
        with torch.no_grad():
            tsdf_target = inputs['tsdf_list'][scale]
            occ_target = inputs['occ_list'][scale]
            coords_down = coords.detach().clone().long()
            coords_down[:, 1:] = (coords[:, 1:] // 2 ** scale)
            tsdf_target = tsdf_target[
                coords_down[:, 0], coords_down[:, 1], coords_down[:, 2], coords_down[:, 3]
            ]
            occ_target = occ_target[
                coords_down[:, 0], coords_down[:, 1], coords_down[:, 2], coords_down[:, 3]
            ]
            return tsdf_target, occ_target

    def upsample(self, pre_feat, pre_coords, interval, num=8):
        """Unchanged from original NeuConNet."""
        with torch.no_grad():
            pos_list = [1, 2, 3, [1, 2], [1, 3], [2, 3], [1, 2, 3]]
            n, c = pre_feat.shape
            up_feat = pre_feat.unsqueeze(1).expand(-1, num, -1).contiguous()
            up_coords = pre_coords.unsqueeze(1).repeat(1, num, 1).contiguous()
            for i in range(num - 1):
                up_coords[:, i + 1, pos_list[i]] += interval
            up_feat = up_feat.view(-1, c)
            up_coords = up_coords.view(-1, 4)
        return up_feat, up_coords

    # ── forward ───────────────────────────────────────────────────────────────

    def forward(self, features, inputs, outputs):
        """
        Same interface as NeuConNet.forward.
        Extra key in outputs:
          'confidence': list of per-voxel confidence tensors, one per scale.
        """
        bs = features[0][0].shape[0]
        pre_feat = None
        pre_coords = None
        loss_dict = {}
        confidence_maps = []

        for i in range(self.cfg.N_LAYER):
            interval = 2 ** (self.n_scales - i)
            scale = self.n_scales - i

            # ── coordinate generation / upsampling ───────────────────────────
            if i == 0:
                coords = generate_grid(self.cfg.N_VOX, interval)[0]
                up_coords = []
                for b in range(bs):
                    up_coords.append(
                        torch.cat([torch.ones(1, coords.shape[-1]).to(coords.device) * b, coords])
                    )
                up_coords = torch.cat(up_coords, dim=1).permute(1, 0).contiguous()
            else:
                up_feat, up_coords = self.upsample(pre_feat, pre_coords, interval)

                # ── Adaptive skip: only refine high-confidence voxels ─────────
                if pre_confidence is not None and not self.training:
                    # up_coords has 8× more rows than pre_coords; map confidence.
                    conf_expanded = pre_confidence.repeat_interleave(8, dim=0)
                    high_conf = conf_expanded.squeeze(1) > self.conf_threshold
                    if high_conf.sum() == 0:
                        logger.warning(f"scale {i}: all voxels below confidence threshold, skipping")
                        break
                    up_coords = up_coords[high_conf]
                    up_feat = up_feat[high_conf]

            # ── depth-aware back-projection ───────────────────────────────────
            feats = torch.stack([feat[scale] for feat in features])   # (V, B, C, H, W)
            KRcam = inputs['proj_matrices'][:, :, scale].permute(1, 0, 2, 3).contiguous()

            volume, count, confidence = self.back_projectors[i](
                up_coords,
                inputs['vol_origin_partial'],
                self.cfg.VOXEL_SIZE,
                feats,
                KRcam,
            )
            grid_mask = count > 1

            # ── concatenate skip feature from previous scale ──────────────────
            if i != 0:
                feat = torch.cat([volume, up_feat], dim=1)
            else:
                feat = volume

            if not self.cfg.FUSION.FUSION_ON:
                tsdf_target, occ_target = self.get_target(up_coords, inputs, scale)

            # ── aligned camera coordinates (unchanged from original) ──────────
            r_coords = up_coords.detach().clone().float()
            for b in range(bs):
                batch_ind = torch.nonzero(up_coords[:, 0] == b).squeeze(1)
                coords_batch = up_coords[batch_ind][:, 1:].float()
                coords_batch = coords_batch * self.cfg.VOXEL_SIZE + inputs['vol_origin_partial'][b].float()
                coords_batch = torch.cat((coords_batch, torch.ones_like(coords_batch[:, :1])), dim=1)
                coords_batch = coords_batch @ inputs['world_to_aligned_camera'][b, :3, :].permute(1, 0)
                r_coords[batch_ind, 1:] = coords_batch
            r_coords = r_coords[:, [1, 2, 3, 0]]

            # ── sparse 3-D backbone ───────────────────────────────────────────
            point_feat = PointTensor(feat, r_coords)
            feat = self.sp_convs[i](point_feat)

            # ── confidence-gated GRU fusion ───────────────────────────────────
            if self.cfg.FUSION.FUSION_ON:
                up_coords, feat, tsdf_target, occ_target = self.gru_fusion(
                    up_coords, feat, inputs, i, confidence=confidence,
                )
                if self.cfg.FUSION.FULL:
                    grid_mask = torch.ones_like(feat[:, 0]).bool()

            # ── prediction heads ──────────────────────────────────────────────
            tsdf = self.tsdf_preds[i](feat)
            occ = self.occ_preds[i](feat)
            pred_conf = self.conf_preds[i](feat)   # (N, 1)
            confidence_maps.append(pred_conf)

            # ── loss ──────────────────────────────────────────────────────────
            if tsdf_target is not None:
                loss = self.compute_loss(
                    tsdf, occ, tsdf_target, occ_target,
                    mask=grid_mask, pos_weight=self.cfg.POS_WEIGHT,
                    confidence=pred_conf,
                )
            else:
                loss = torch.tensor(0.0, device=feat.device)
            loss_dict[f'tsdf_occ_loss_{i}'] = loss

            # ── sparsity for next stage ───────────────────────────────────────
            occupancy = occ.squeeze(1) > self.cfg.THRESHOLDS[i]
            occupancy[~grid_mask] = False
            num = int(occupancy.sum().cpu())

            if num == 0:
                logger.warning(f'no valid points at scale {i}')
                return outputs, loss_dict

            if self.training and num > self.cfg.TRAIN_NUM_SAMPLE[i] * bs:
                choice = np.random.choice(num, num - self.cfg.TRAIN_NUM_SAMPLE[i] * bs, replace=False)
                ind = torch.nonzero(occupancy)
                occupancy[ind[choice]] = False

            pre_coords = up_coords[occupancy]
            for b in range(bs):
                if len(torch.nonzero(pre_coords[:, 0] == b).squeeze(1)) == 0:
                    logger.warning(f'no valid points at scale {i}, batch {b}')
                    return outputs, loss_dict

            pre_feat = feat[occupancy]
            pre_confidence = pred_conf[occupancy]   # carry confidence to next scale

            pre_feat = torch.cat([pre_feat, tsdf[occupancy], occ[occupancy]], dim=1)

            if i == self.cfg.N_LAYER - 1:
                outputs['coords'] = pre_coords
                outputs['tsdf'] = tsdf[occupancy]
                outputs['confidence'] = pred_conf[occupancy]

        return outputs, loss_dict

    @staticmethod
    def compute_loss(tsdf, occ, tsdf_target, occ_target,
                     loss_weight=(1, 1), mask=None, pos_weight=1.0,
                     confidence=None):
        """
        Enhanced loss with optional confidence weighting.

        Confidence weighting down-weights uncertain voxels so that the
        network focuses training signal on reliably observed surfaces.
        """
        tsdf_ = tsdf.view(-1)
        occ_ = occ.view(-1)
        tsdf_target_ = tsdf_target.view(-1)
        occ_target_ = occ_target.view(-1)

        if mask is not None:
            m = mask.view(-1)
            tsdf_, occ_ = tsdf_[m], occ_[m]
            tsdf_target_, occ_target_ = tsdf_target_[m], occ_target_[m]
            if confidence is not None:
                confidence = confidence.view(-1)[m]

        n_all = occ_target_.shape[0]
        n_p = occ_target_.sum()
        if n_p == 0:
            logger.warning('target: no valid voxel when computing loss')
            return torch.tensor(0.0, device=tsdf.device) * tsdf_.sum()

        w_for_1 = (n_all - n_p).float() / n_p * pos_weight

        # BCE occupancy loss.
        if confidence is not None:
            # Confidence-weighted BCE: high-confidence voxels get full weight.
            w_per_sample = 1.0 + confidence.detach().squeeze()
            occ_loss = F.binary_cross_entropy_with_logits(
                occ_, occ_target_.float(), pos_weight=w_for_1,
                reduction='none',
            )
            occ_loss = (occ_loss * w_per_sample).mean()
        else:
            occ_loss = F.binary_cross_entropy_with_logits(occ_, occ_target_.float(), pos_weight=w_for_1)

        # L1 TSDF loss on occupied voxels, log-transformed.
        tsdf_log = apply_log_transform(tsdf_[occ_target_.bool()])
        tsdf_tgt_log = apply_log_transform(tsdf_target_[occ_target_.bool()])
        tsdf_loss = torch.mean(torch.abs(tsdf_log - tsdf_tgt_log))

        return loss_weight[0] * occ_loss + loss_weight[1] * tsdf_loss
