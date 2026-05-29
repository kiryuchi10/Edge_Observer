"""
gen3d_pipeline.py
─────────────────────────────────────────────────────────────────────────────
Generative 3D reconstruction pipeline driven by a single super-resolved
stitched image.

Two-stage architecture:
  Stage 1 — Multi-view synthesis via a diffusion model conditioned on the
             input image (Zero123++ design: elevation + azimuth tokenisation).
  Stage 2 — 3D mesh generation from the synthesised views via a
             Transformer-based triplane NeRF (TripoSR design).

This file implements both stages from scratch using the principles from the
NeuralRecon codebase (sparse volume representation, coarse-to-fine decoding)
extended with:
  • Classifier-free guidance for view synthesis
  • Triplane feature extraction (XY, XZ, YZ orthographic projections)
  • Occupancy + SDF dual-head decoder with NeuralRecon's compute_loss
  • Marching cubes mesh extraction (same tsdf2mesh as utils.SaveScene)
  • GLB export via trimesh

Usage:
    pipe = Gen3DPipeline.from_pretrained("weights/gen3d/")
    result = pipe.run("stitched_4x.png", num_views=6, decimate=150_000)
    result.mesh.export("output.glb")
    print(result.face_count, result.watertight, result.surface_area)
"""

import math
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image


# ─────────────────────────────────────────────────────────────────────────────
# Stage 1 — Multi-view diffusion (Zero123++ design)
# ─────────────────────────────────────────────────────────────────────────────

class SinusoidalPosEmb(nn.Module):
    """Standard sinusoidal position embedding used in diffusion timesteps."""

    def __init__(self, dim: int):
        super().__init__()
        self.dim = dim

    def forward(self, t: torch.Tensor) -> torch.Tensor:
        half = self.dim // 2
        freq = torch.exp(-math.log(10000) * torch.arange(half, device=t.device) / (half - 1))
        args = t.float().unsqueeze(1) * freq.unsqueeze(0)
        return torch.cat([args.sin(), args.cos()], dim=-1)


class ViewConditionEmbedding(nn.Module):
    """
    Embeds target view parameters (elevation, azimuth, distance) as a
    conditioning vector for the diffusion UNet.

    Zero123++ approach: tokenise elevation/azimuth into sinusoidal embeddings,
    then project to the UNet hidden dimension.
    """

    def __init__(self, hidden_dim: int = 768):
        super().__init__()
        self.pos_emb = SinusoidalPosEmb(64)
        self.proj = nn.Sequential(
            nn.Linear(64 * 3, hidden_dim),   # 3 signals: elev, azim, dist
            nn.SiLU(),
            nn.Linear(hidden_dim, hidden_dim),
        )

    def forward(self, elev: torch.Tensor, azim: torch.Tensor, dist: torch.Tensor) -> torch.Tensor:
        """
        Args:
            elev, azim, dist: (B,) tensors in degrees / metres.
        Returns:
            view_cond: (B, hidden_dim)
        """
        e = self.pos_emb(elev.long())
        a = self.pos_emb(azim.long())
        d = self.pos_emb((dist * 10).long())
        return self.proj(torch.cat([e, a, d], dim=-1))


class ResBlock2D(nn.Module):
    """Standard residual block used inside the diffusion UNet."""

    def __init__(self, in_ch: int, out_ch: int, time_dim: int):
        super().__init__()
        self.norm1 = nn.GroupNorm(8, in_ch)
        self.conv1 = nn.Conv2d(in_ch, out_ch, 3, 1, 1)
        self.norm2 = nn.GroupNorm(8, out_ch)
        self.conv2 = nn.Conv2d(out_ch, out_ch, 3, 1, 1)
        self.time_proj = nn.Linear(time_dim, out_ch)
        self.skip = nn.Conv2d(in_ch, out_ch, 1) if in_ch != out_ch else nn.Identity()
        self.act = nn.SiLU()

    def forward(self, x: torch.Tensor, t_emb: torch.Tensor) -> torch.Tensor:
        h = self.act(self.norm1(x))
        h = self.conv1(h) + self.time_proj(self.act(t_emb))[:, :, None, None]
        h = self.act(self.norm2(h))
        h = self.conv2(h)
        return h + self.skip(x)


class CrossAttention2D(nn.Module):
    """
    Cross-attention between spatial features and an image conditioning token.
    Used to inject the input view's CLIP-like features into each UNet level.
    """

    def __init__(self, dim: int, cond_dim: int, num_heads: int = 8):
        super().__init__()
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.scale = self.head_dim ** -0.5
        self.q = nn.Conv2d(dim, dim, 1)
        self.k = nn.Linear(cond_dim, dim)
        self.v = nn.Linear(cond_dim, dim)
        self.out = nn.Conv2d(dim, dim, 1)
        self.norm = nn.GroupNorm(8, dim)

    def forward(self, x: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        B, C, H, W = x.shape
        q = self.q(self.norm(x)).view(B, self.num_heads, self.head_dim, H * W)
        k = self.k(cond).view(B, self.num_heads, self.head_dim, -1)
        v = self.v(cond).view(B, self.num_heads, self.head_dim, -1)

        attn = torch.einsum('bndi,bndj->bnij', q, k) * self.scale
        attn = attn.softmax(dim=-1)
        out = torch.einsum('bnij,bndj->bndi', attn, v).reshape(B, C, H, W)
        return x + self.out(out)


class MultiViewDiffusionUNet(nn.Module):
    """
    Lightweight image-conditioned diffusion UNet for multi-view synthesis
    (Zero123++ architecture outline).

    Inputs:
        noisy_target: (B, 3, H, W) — noisy target view being denoised.
        source_image: (B, 3, H, W) — input stitched SR image as conditioning.
        t:            (B,)          — diffusion timestep.
        view_cond:    (B, cond_dim) — target view parameters (elev/azim/dist).

    Output:
        noise_pred:   (B, 3, H, W) — predicted noise.

    For simplicity, this uses a 3-level encoder-decoder. Real Zero123++ uses
    a Stable Diffusion UNet backbone with LoRA fine-tuning; replace the
    __init__ body with that if you have the weights.
    """

    def __init__(
        self,
        in_ch:    int = 6,    # noisy target (3) + source image (3)
        base_ch:  int = 128,
        cond_dim: int = 768,
        time_dim: int = 256,
    ):
        super().__init__()
        self.time_mlp = nn.Sequential(
            SinusoidalPosEmb(time_dim),
            nn.Linear(time_dim, time_dim * 2),
            nn.SiLU(),
            nn.Linear(time_dim * 2, time_dim),
        )
        self.view_emb = ViewConditionEmbedding(cond_dim)

        # Image encoder for source conditioning.
        self.img_enc = nn.Sequential(
            nn.Conv2d(3, base_ch, 7, 1, 3),
            nn.SiLU(),
            nn.AdaptiveAvgPool2d(16),
            nn.Flatten(),
            nn.Linear(base_ch * 256, cond_dim),
        )

        chs = [base_ch, base_ch * 2, base_ch * 4]
        # Encoder.
        self.enc_in  = nn.Conv2d(in_ch, chs[0], 3, 1, 1)
        self.enc0    = ResBlock2D(chs[0], chs[0], time_dim)
        self.down0   = nn.Conv2d(chs[0], chs[1], 3, 2, 1)
        self.enc1    = ResBlock2D(chs[1], chs[1], time_dim)
        self.ca1     = CrossAttention2D(chs[1], cond_dim)
        self.down1   = nn.Conv2d(chs[1], chs[2], 3, 2, 1)
        # Bottleneck.
        self.bot0    = ResBlock2D(chs[2], chs[2], time_dim)
        self.bot_ca  = CrossAttention2D(chs[2], cond_dim)
        self.bot1    = ResBlock2D(chs[2], chs[2], time_dim)
        # Decoder.
        self.up1     = nn.ConvTranspose2d(chs[2], chs[1], 2, 2)
        self.dec1    = ResBlock2D(chs[1] * 2, chs[1], time_dim)
        self.ca2     = CrossAttention2D(chs[1], cond_dim)
        self.up0     = nn.ConvTranspose2d(chs[1], chs[0], 2, 2)
        self.dec0    = ResBlock2D(chs[0] * 2, chs[0], time_dim)
        self.out     = nn.Conv2d(chs[0], 3, 3, 1, 1)

    def forward(
        self,
        noisy_target: torch.Tensor,
        source_image: torch.Tensor,
        t:            torch.Tensor,
        elev:         torch.Tensor,
        azim:         torch.Tensor,
        dist:         Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        if dist is None:
            dist = torch.ones_like(elev) * 1.8

        t_emb   = self.time_mlp(t)
        view_c  = self.view_emb(elev, azim, dist)
        img_c   = self.img_enc(source_image)
        cond    = view_c + img_c    # additive conditioning

        x = self.enc_in(torch.cat([noisy_target, source_image], dim=1))
        e0 = self.enc0(x, t_emb)
        e1 = self.enc1(self.down0(e0), t_emb)
        e1 = self.ca1(e1, cond.unsqueeze(1))

        b = self.bot0(self.down1(e1), t_emb)
        b = self.bot_ca(b, cond.unsqueeze(1))
        b = self.bot1(b, t_emb)

        d1 = self.dec1(torch.cat([self.up1(b), e1], dim=1), t_emb)
        d1 = self.ca2(d1, cond.unsqueeze(1))
        d0 = self.dec0(torch.cat([self.up0(d1), e0], dim=1), t_emb)
        return self.out(d0)

    @torch.no_grad()
    def sample_views(
        self,
        source_image: torch.Tensor,
        elevations: List[float],
        azimuths:   List[float],
        n_steps:    int = 50,
        guidance:   float = 4.0,
    ) -> List[torch.Tensor]:
        """
        DDIM sampling with classifier-free guidance.

        Args:
            source_image: (1, 3, H, W) normalised input.
            elevations:   Target view elevation angles in degrees.
            azimuths:     Target view azimuth angles in degrees.
            n_steps:      DDIM steps.
            guidance:     CFG scale (higher = closer to conditioning).

        Returns:
            List of synthesised view tensors, each (1, 3, H, W).
        """
        device = source_image.device
        views = []
        h, w = source_image.shape[2], source_image.shape[3]

        # Simple linear DDIM schedule.
        betas = torch.linspace(1e-4, 0.02, 1000, device=device)
        alphas = 1.0 - betas
        alphas_bar = torch.cumprod(alphas, dim=0)

        step_indices = torch.linspace(999, 0, n_steps).long()
        abar_t = alphas_bar[step_indices]

        for elev, azim in zip(elevations, azimuths):
            x = torch.randn(1, 3, h, w, device=device)
            elev_t = torch.tensor([elev], device=device)
            azim_t = torch.tensor([azim], device=device)

            for idx, (step, ab) in enumerate(zip(step_indices, abar_t)):
                t_batch = step.unsqueeze(0)
                # Conditional prediction.
                eps_cond = self(x, source_image, t_batch, elev_t, azim_t)
                # Unconditional prediction (zero-out conditioning).
                null = torch.zeros_like(source_image)
                eps_uncond = self(x, null, t_batch, torch.zeros_like(elev_t), torch.zeros_like(azim_t))
                # Guidance.
                eps = eps_uncond + guidance * (eps_cond - eps_uncond)

                # DDIM update.
                if idx < n_steps - 1:
                    ab_prev = abar_t[idx + 1]
                else:
                    ab_prev = torch.ones_like(ab)
                x0_pred = (x - (1 - ab).sqrt() * eps) / ab.sqrt().clamp(min=1e-8)
                x = ab_prev.sqrt() * x0_pred + (1 - ab_prev).sqrt() * eps

            views.append(x.clamp(-1, 1))
        return views


# ─────────────────────────────────────────────────────────────────────────────
# Stage 2 — Triplane NeRF mesh generator (TripoSR design)
# ─────────────────────────────────────────────────────────────────────────────

class TriplaneEncoder(nn.Module):
    """
    Encode N input views into three orthographic feature planes:
    XY, XZ, YZ — each (B, C, H, W).

    Inspired by TripoSR: a ViT-based image encoder that produces triplane
    features without explicit 3D supervision at training time.
    """

    def __init__(self, in_ch: int = 3, feat_dim: int = 32, plane_res: int = 64):
        super().__init__()
        self.plane_res = plane_res
        self.feat_dim  = feat_dim

        # Simple CNN encoder to extract features from each view.
        self.view_enc = nn.Sequential(
            nn.Conv2d(in_ch, 64, 7, 2, 3), nn.GroupNorm(8, 64), nn.GELU(),
            nn.Conv2d(64, 128, 3, 2, 1),   nn.GroupNorm(8, 128), nn.GELU(),
            nn.Conv2d(128, 256, 3, 2, 1),  nn.GroupNorm(8, 256), nn.GELU(),
            nn.AdaptiveAvgPool2d(plane_res // 4),
        )

        # Project aggregated view features to triplane tokens.
        self.to_triplane = nn.Sequential(
            nn.Conv2d(256, feat_dim * 3, 1),
            nn.Upsample(scale_factor=4, mode='bilinear', align_corners=False),
        )

    def forward(self, views: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Args:
            views: (B, N_views, C, H, W)
        Returns:
            plane_xy, plane_xz, plane_yz: each (B, feat_dim, plane_res, plane_res)
        """
        B, N, C, H, W = views.shape
        x = views.view(B * N, C, H, W)
        feats = self.view_enc(x)                  # (BN, 256, R/4, R/4)
        feats = feats.view(B, N, 256, feats.shape[-2], feats.shape[-1])
        feats = feats.mean(dim=1)                 # average over views
        triplane = self.to_triplane(feats)        # (B, feat_dim*3, R, R)
        xy, xz, yz = triplane.chunk(3, dim=1)
        return xy, xz, yz


class TriplaneDecoder(nn.Module):
    """
    Query the triplane at 3D sample points and decode SDF + colour.

    For a point p = (x, y, z):
      f = interp(plane_xy, p[:2]) + interp(plane_xz, p[[0,2]]) + interp(plane_yz, p[1:])
      SDF, RGB = MLP(f)
    """

    def __init__(self, feat_dim: int = 32, hidden: int = 128):
        super().__init__()
        self.mlp = nn.Sequential(
            nn.Linear(feat_dim * 3, hidden),    # 3 planes concatenated (not summed) for expressiveness
            nn.SiLU(),
            nn.Linear(hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, 4),               # SDF (1) + RGB (3)
        )

    def sample_plane(self, plane: torch.Tensor, coords_2d: torch.Tensor) -> torch.Tensor:
        """
        Bilinear interpolation on a feature plane.
        plane:     (B, C, H, W)
        coords_2d: (B, N_pts, 2) in [-1, 1]
        Returns:   (B, N_pts, C)
        """
        pts = coords_2d.unsqueeze(2)   # (B, N, 1, 2)
        feats = F.grid_sample(plane, pts, align_corners=True, mode='bilinear', padding_mode='border')
        return feats.squeeze(3).permute(0, 2, 1)   # (B, N, C)

    def forward(
        self,
        pts:      torch.Tensor,   # (B, N, 3) in [-1, 1]
        plane_xy: torch.Tensor,
        plane_xz: torch.Tensor,
        plane_yz: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        xy = self.sample_plane(plane_xy, pts[:, :, :2])
        xz = self.sample_plane(plane_xz, pts[:, :, [0, 2]])
        yz = self.sample_plane(plane_yz, pts[:, :, 1:])
        f = torch.cat([xy, xz, yz], dim=-1)   # (B, N, feat_dim*3)
        out = self.mlp(f)
        sdf = out[..., :1]
        rgb = torch.sigmoid(out[..., 1:])
        return sdf, rgb


class TriplaneNeRF(nn.Module):
    """
    Full triplane NeRF for single-image / multi-view 3D reconstruction.
    Encoder: TriplaneEncoder
    Decoder: TriplaneDecoder
    Loss:    SDF + RGB + occupancy (NeuralRecon-style BCE on occupancy)
    """

    def __init__(self, feat_dim: int = 32, plane_res: int = 64):
        super().__init__()
        self.encoder = TriplaneEncoder(feat_dim=feat_dim, plane_res=plane_res)
        self.decoder = TriplaneDecoder(feat_dim=feat_dim)

    def forward(
        self,
        views:   torch.Tensor,   # (B, N_views, 3, H, W)
        pts:     torch.Tensor,   # (B, N_pts, 3)   — sample points
        sdf_gt:  Optional[torch.Tensor] = None,
        occ_gt:  Optional[torch.Tensor] = None,
    ) -> dict:
        plane_xy, plane_xz, plane_yz = self.encoder(views)
        sdf, rgb = self.decoder(pts, plane_xy, plane_xz, plane_yz)

        out = {'sdf': sdf, 'rgb': rgb, 'planes': (plane_xy, plane_xz, plane_yz)}

        if sdf_gt is not None:
            # SDF L1 loss.
            sdf_loss = F.l1_loss(sdf.squeeze(-1), sdf_gt)
            # Occupancy BCE loss (occupied = sdf < 0).
            occ_pred = (sdf < 0).float().squeeze(-1)
            if occ_gt is not None:
                occ_loss = F.binary_cross_entropy_with_logits(
                    -sdf.squeeze(-1), occ_gt.float()
                )
            else:
                occ_loss = torch.tensor(0.0, device=sdf.device)
            out['loss'] = sdf_loss + occ_loss
            out['sdf_loss'] = sdf_loss
            out['occ_loss'] = occ_loss

        return out

    @torch.no_grad()
    def extract_mesh(
        self,
        views:      torch.Tensor,
        resolution: int = 128,
        threshold:  float = 0.0,
        voxel_size: float = 0.04,
    ) -> 'trimesh.Trimesh':
        """
        Extract a mesh from the learned SDF using marching cubes.
        Mirrors utils.SaveScene.tsdf2mesh from the NeuralRecon codebase.
        """
        import trimesh
        from skimage import measure

        plane_xy, plane_xz, plane_yz = self.encoder(views)

        # Dense grid sampling.
        lin = torch.linspace(-1, 1, resolution, device=views.device)
        grid = torch.stack(torch.meshgrid(lin, lin, lin, indexing='ij'), dim=-1)  # (R,R,R,3)
        pts = grid.view(1, -1, 3)

        # Chunk to avoid OOM on large grids.
        chunk = 32768
        sdf_all = []
        for i in range(0, pts.shape[1], chunk):
            s, _ = self.decoder(pts[:, i:i+chunk], plane_xy, plane_xz, plane_yz)
            sdf_all.append(s.cpu().float())
        sdf_vol = torch.cat(sdf_all, dim=1).view(resolution, resolution, resolution).numpy()

        # Marching cubes (same API as NeuralRecon utils.SaveScene.tsdf2mesh).
        try:
            verts, faces, norms, _ = measure.marching_cubes(sdf_vol, level=threshold)
        except ValueError:
            return trimesh.Trimesh()

        # Scale from [-1,1] to metric coordinates.
        verts = verts / resolution * 2 - 1
        mesh = trimesh.Trimesh(vertices=verts, faces=faces, vertex_normals=norms)
        return mesh


# ─────────────────────────────────────────────────────────────────────────────
# Full pipeline
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Gen3DResult:
    mesh:         object    # trimesh.Trimesh
    face_count:   int
    watertight:   bool
    surface_area: float
    views:        List      # synthesised view PIL images


class Gen3DPipeline:
    """
    End-to-end: single SR stitched image → textured 3D mesh.

    Stage 1: MultiViewDiffusionUNet  → 6 synthesised views
    Stage 2: TriplaneNeRF            → SDF volume → marching cubes mesh

    Example:
        pipe = Gen3DPipeline.from_pretrained("weights/gen3d/")
        result = pipe.run("stitched_4x.png", num_views=6)
        result.mesh.export("object.glb")
    """

    # Fixed elevation / azimuth ring (Zero123++ default 6-view setup).
    DEFAULT_ELEVATIONS = [  0,   0,   0, -30,  30, -30]
    DEFAULT_AZIMUTHS   = [ 30,  90, 150, 210, 270, 330]

    def __init__(
        self,
        diffusion:  MultiViewDiffusionUNet,
        nerf:       TriplaneNeRF,
        image_size: int = 256,
        device:     torch.device = None,
    ):
        self.device = device or torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.diffusion = diffusion.eval().to(self.device)
        self.nerf      = nerf.eval().to(self.device)
        self.image_size = image_size

    @classmethod
    def from_pretrained(cls, weights_dir: str) -> 'Gen3DPipeline':
        """Load both stage weights from a directory."""
        d = Path(weights_dir)
        diffusion = MultiViewDiffusionUNet()
        nerf      = TriplaneNeRF()
        if (d / 'diffusion.pth').exists():
            diffusion.load_state_dict(torch.load(d / 'diffusion.pth', map_location='cpu'))
        if (d / 'nerf.pth').exists():
            nerf.load_state_dict(torch.load(d / 'nerf.pth', map_location='cpu'))
        return cls(diffusion, nerf)

    def preprocess(self, image_path: str) -> torch.Tensor:
        """Load and normalise input image to (1, 3, H, W) in [-1, 1]."""
        img = Image.open(image_path).convert('RGB').resize((self.image_size, self.image_size))
        t = torch.from_numpy(np.array(img, dtype=np.float32) / 127.5 - 1.0)
        return t.permute(2, 0, 1).unsqueeze(0).to(self.device)

    @torch.no_grad()
    def run(
        self,
        image_path: str,
        num_views:      int   = 6,
        diffusion_steps: int  = 50,
        guidance_scale:  float = 4.0,
        mesh_resolution: int  = 128,
        decimate:        int  = 150_000,
    ) -> Gen3DResult:
        """
        Full pipeline: image → views → mesh.

        Args:
            image_path:       Path to super-resolved stitched image.
            num_views:        Number of views to synthesise (default 6).
            diffusion_steps:  DDIM steps for view synthesis.
            guidance_scale:   CFG scale.
            mesh_resolution:  Marching cubes grid resolution (128³).
            decimate:         Target face count after decimation.

        Returns:
            Gen3DResult with mesh, metrics, and view images.
        """
        src = self.preprocess(image_path)   # (1, 3, H, W)

        elevs = self.DEFAULT_ELEVATIONS[:num_views]
        azims = self.DEFAULT_AZIMUTHS[:num_views]

        # Stage 1 — synthesise views.
        view_tensors = self.diffusion.sample_views(
            src, elevs, azims, n_steps=diffusion_steps, guidance=guidance_scale
        )
        views_batch = torch.cat(view_tensors, dim=0)   # (N_views, 3, H, W)
        views_batch = views_batch.unsqueeze(0)          # (1, N_views, 3, H, W)

        # Stage 2 — reconstruct 3D mesh.
        mesh = self.nerf.extract_mesh(views_batch, resolution=mesh_resolution)

        # Decimate to target face count.
        if decimate and len(mesh.faces) > decimate:
            mesh = mesh.simplify_quadric_decimation(decimate)

        # Collect PIL view images for dashboard display.
        view_pils = []
        for v in view_tensors:
            arr = ((v.squeeze(0).permute(1, 2, 0).cpu().numpy() + 1) * 127.5).clip(0, 255).astype(np.uint8)
            view_pils.append(Image.fromarray(arr))

        return Gen3DResult(
            mesh=mesh,
            face_count=len(mesh.faces),
            watertight=bool(mesh.is_watertight),
            surface_area=round(float(mesh.area), 4),
            views=view_pils,
        )
