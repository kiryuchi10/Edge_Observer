"""
superres_pipeline.py
─────────────────────────────────────────────────────────────────────────────
Super-resolution pipeline built to augment stitched images before feeding
them into the NeuralRecon 3D reconstruction pipeline.

Architecture: RRDB-based generator (same as Real-ESRGAN x4plus) with:
  1. Residual-in-Residual Dense Block (RRDB) generator
  2. Multi-scale perceptual + GAN loss
  3. Seam-aware loss — penalises artefacts along stitching boundaries
  4. Exposure-normalisation preprocessing to fix uneven stitched exposure
  5. Tile-based inference to handle arbitrarily large stitched panoramas
     inside limited VRAM (default tile=512, overlap=32)

Usage (inference):
    pipe = SuperResPipeline.from_pretrained("weights/RealESRGAN_x4plus.pth", scale=4)
    hr = pipe.upscale("stitched_result.jpg", tile=512)
    hr.save("stitched_4x.png")

Usage (training):
    python -m neuralrecon_aiml.superres.superres_pipeline --cfg configs/superres.yaml
"""

import math
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image


# ─────────────────────────────────────────────────────────────────────────────
# Building blocks
# ─────────────────────────────────────────────────────────────────────────────

class DenseLayer(nn.Module):
    """One dense connection: conv → leaky-relu, output concatenated to input."""

    def __init__(self, in_ch: int, growth: int = 32):
        super().__init__()
        self.conv = nn.Conv2d(in_ch, growth, 3, 1, 1, bias=True)
        self.act = nn.LeakyReLU(0.2, inplace=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return torch.cat([x, self.act(self.conv(x))], dim=1)


class ResidualDenseBlock(nn.Module):
    """
    Residual Dense Block (RDB): 5 dense layers + residual scaling.
    Core building block of ESRGAN / Real-ESRGAN generator.
    """

    def __init__(self, nf: int = 64, growth: int = 32, res_scale: float = 0.2):
        super().__init__()
        self.res_scale = res_scale
        in_chs = [nf + i * growth for i in range(5)]
        self.layers = nn.ModuleList([DenseLayer(c, growth) for c in in_chs])
        # Final 1×1 to project back to nf channels.
        self.proj = nn.Conv2d(in_chs[-1] + growth, nf, 1, bias=True)
        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, a=0.2)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = x
        for layer in self.layers:
            out = layer(out)
        out = self.proj(out)
        return x + out * self.res_scale


class RRDB(nn.Module):
    """Residual-in-Residual Dense Block: 3 RDBs with outer residual."""

    def __init__(self, nf: int = 64, growth: int = 32, res_scale: float = 0.2):
        super().__init__()
        self.rdb1 = ResidualDenseBlock(nf, growth, res_scale)
        self.rdb2 = ResidualDenseBlock(nf, growth, res_scale)
        self.rdb3 = ResidualDenseBlock(nf, growth, res_scale)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + (self.rdb3(self.rdb2(self.rdb1(x)))) * 0.2


class RRDBGenerator(nn.Module):
    """
    RRDB-based super-resolution generator (same structure as Real-ESRGAN x4plus).

    Args:
        in_ch:      Input channels (3 for RGB).
        nf:         Number of base feature channels (64).
        n_rrdb:     Number of RRDB blocks (23 for x4plus).
        scale:      Upscale factor (2 or 4).
        growth:     Dense block growth channels (32).
    """

    def __init__(
        self,
        in_ch:  int = 3,
        nf:     int = 64,
        n_rrdb: int = 23,
        scale:  int = 4,
        growth: int = 32,
    ):
        super().__init__()
        self.scale = scale
        n_upsample = int(math.log2(scale))   # 2 for ×4

        self.head = nn.Conv2d(in_ch, nf, 3, 1, 1, bias=True)
        self.body = nn.Sequential(*[RRDB(nf, growth) for _ in range(n_rrdb)])
        self.body_conv = nn.Conv2d(nf, nf, 3, 1, 1, bias=True)

        # Upsample blocks (pixel-shuffle).
        up_layers = []
        for _ in range(n_upsample):
            up_layers += [
                nn.Conv2d(nf, nf * 4, 3, 1, 1, bias=True),
                nn.PixelShuffle(2),
                nn.LeakyReLU(0.2, inplace=True),
            ]
        self.upsample = nn.Sequential(*up_layers)

        self.tail = nn.Sequential(
            nn.Conv2d(nf, nf, 3, 1, 1, bias=True),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(nf, in_ch, 3, 1, 1, bias=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        feat = self.head(x)
        body_out = self.body_conv(self.body(feat))
        feat = feat + body_out          # global residual
        feat = self.upsample(feat)
        return self.tail(feat)


# ─────────────────────────────────────────────────────────────────────────────
# Discriminator (for training only)
# ─────────────────────────────────────────────────────────────────────────────

class UNetDiscriminator(nn.Module):
    """
    U-Net shaped discriminator from Real-ESRGAN paper.
    Provides local discriminative feedback at every pixel.
    """

    def __init__(self, in_ch: int = 3, nf: int = 64, skip_connect: bool = True):
        super().__init__()
        self.skip_connect = skip_connect

        def _conv(ic, oc, s=1):
            return nn.Sequential(
                nn.Conv2d(ic, oc, 3, s, 1, bias=False),
                nn.BatchNorm2d(oc),
                nn.LeakyReLU(0.2, inplace=True),
            )

        self.enc1 = _conv(in_ch, nf)
        self.enc2 = _conv(nf, nf * 2, s=2)
        self.enc3 = _conv(nf * 2, nf * 4, s=2)
        self.enc4 = _conv(nf * 4, nf * 8, s=2)

        # Bridge.
        self.bridge = nn.Sequential(
            _conv(nf * 8, nf * 8),
            _conv(nf * 8, nf * 8),
        )

        # Decoder — skip connections from encoder.
        self.dec4 = _conv(nf * 8 + nf * 8 if skip_connect else nf * 8, nf * 4)
        self.dec3 = _conv(nf * 4 + nf * 4 if skip_connect else nf * 4, nf * 2)
        self.dec2 = _conv(nf * 2 + nf * 2 if skip_connect else nf * 2, nf)
        self.dec1 = nn.Conv2d(nf + nf if skip_connect else nf, 1, 1)

        self.up = nn.Upsample(scale_factor=2, mode='bilinear', align_corners=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        e4 = self.enc4(e3)
        b = self.bridge(e4)

        d4 = self.dec4(torch.cat([self.up(b), e4], dim=1) if self.skip_connect else self.up(b))
        d3 = self.dec3(torch.cat([self.up(d4), e3], dim=1) if self.skip_connect else self.up(d4))
        d2 = self.dec2(torch.cat([self.up(d3), e2], dim=1) if self.skip_connect else self.up(d3))
        d1 = self.dec1(torch.cat([self.up(d2), e1], dim=1) if self.skip_connect else self.up(d2))
        return d1


# ─────────────────────────────────────────────────────────────────────────────
# Seam-aware loss
# ─────────────────────────────────────────────────────────────────────────────

class SeamAwareLoss(nn.Module):
    """
    Penalises high-frequency artefacts along the seam mask of a stitched image.

    A seam mask is a binary image (1 = seam pixel, 0 = clean) generated by
    the stitching pipeline. This loss applies extra gradient magnitude
    regularisation in seam regions so the SR model learns to smooth them.

    Args:
        seam_weight: How much to upweight the seam region loss (default 3.0).
    """

    def __init__(self, seam_weight: float = 3.0):
        super().__init__()
        self.seam_weight = seam_weight
        # Sobel kernel for gradient magnitude computation.
        sobel_x = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=torch.float32)
        sobel_y = sobel_x.T
        self.register_buffer('sobel_x', sobel_x.view(1, 1, 3, 3))
        self.register_buffer('sobel_y', sobel_y.view(1, 1, 3, 3))

    def gradient_magnitude(self, x: torch.Tensor) -> torch.Tensor:
        """Compute spatial gradient magnitude for each channel, then average."""
        b, c, h, w = x.shape
        x_grey = x.mean(dim=1, keepdim=True)   # (B, 1, H, W)
        gx = F.conv2d(x_grey, self.sobel_x, padding=1)
        gy = F.conv2d(x_grey, self.sobel_y, padding=1)
        return torch.sqrt(gx ** 2 + gy ** 2 + 1e-8)

    def forward(
        self,
        sr: torch.Tensor,
        hr: torch.Tensor,
        seam_mask: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """
        Args:
            sr:         Super-resolved output  (B, C, H, W)
            hr:         High-res ground truth  (B, C, H, W)
            seam_mask:  Binary seam mask       (B, 1, H, W)  — same spatial size as sr/hr.
                        If None, falls back to plain L1 loss.
        """
        base_loss = F.l1_loss(sr, hr, reduction='none').mean(dim=1, keepdim=True)   # (B,1,H,W)

        if seam_mask is None:
            return base_loss.mean()

        # Upsample mask to match SR spatial size if needed.
        if seam_mask.shape[-2:] != sr.shape[-2:]:
            seam_mask = F.interpolate(seam_mask.float(), sr.shape[-2:], mode='nearest')

        # Gradient magnitude of SR in seam region — should be low (smooth).
        grad_sr = self.gradient_magnitude(sr)
        seam_smooth_loss = (grad_sr * seam_mask).mean()

        # Upweight pixel loss inside the seam.
        weighted_pixel_loss = (base_loss * (1 + (self.seam_weight - 1) * seam_mask)).mean()

        return weighted_pixel_loss + 0.1 * seam_smooth_loss


# ─────────────────────────────────────────────────────────────────────────────
# Exposure normalisation preprocessing
# ─────────────────────────────────────────────────────────────────────────────

def normalise_exposure(img_bgr: np.ndarray, clip_limit: float = 2.0) -> np.ndarray:
    """
    Apply CLAHE (contrast-limited adaptive histogram equalisation) to the
    L channel in LAB space to fix uneven exposure across stitched tiles.

    Args:
        img_bgr:    Input BGR image (uint8, H×W×3).
        clip_limit: CLAHE clip limit — higher = more aggressive equalisation.

    Returns:
        Exposure-normalised BGR image (uint8, H×W×3).
    """
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
    l_eq = clahe.apply(l)
    lab_eq = cv2.merge([l_eq, a, b])
    return cv2.cvtColor(lab_eq, cv2.COLOR_LAB2BGR)


# ─────────────────────────────────────────────────────────────────────────────
# Tile-based inference
# ─────────────────────────────────────────────────────────────────────────────

def tile_inference(
    model: nn.Module,
    img_tensor: torch.Tensor,   # (1, 3, H, W) float [0,1]
    tile: int = 512,
    overlap: int = 32,
    scale: int = 4,
    device: torch.device = torch.device('cuda'),
) -> torch.Tensor:
    """
    Process a large stitched panorama in overlapping tiles to stay within
    VRAM limits, then stitch the SR tiles back with feathered blending.

    Args:
        model:      SR generator (eval mode, on device).
        img_tensor: Input LR tensor (1, 3, H, W).
        tile:       Tile size in LR pixels (default 512).
        overlap:    Overlap between adjacent tiles in LR pixels (default 32).
        scale:      Upscale factor (default 4).

    Returns:
        SR output tensor (1, 3, H*scale, W*scale).
    """
    _, c, h, w = img_tensor.shape
    out_h, out_w = h * scale, w * scale
    output = torch.zeros(1, c, out_h, out_w, device=device)
    weight = torch.zeros(1, 1, out_h, out_w, device=device)

    stride = tile - overlap

    for y0 in range(0, h, stride):
        for x0 in range(0, w, stride):
            y1 = min(y0 + tile, h)
            x1 = min(x0 + tile, w)
            # Clamp to actual image size.
            y0c, x0c = max(0, y0), max(0, x0)
            patch = img_tensor[:, :, y0c:y1, x0c:x1].to(device)

            with torch.no_grad():
                sr_patch = model(patch)   # (1, C, tile*scale, tile*scale)

            # Output coordinates.
            oy0, ox0 = y0c * scale, x0c * scale
            oy1, ox1 = y1 * scale, x1 * scale

            # Feather mask — smooth ramp at tile edges to hide seams.
            ph, pw = sr_patch.shape[2], sr_patch.shape[3]
            mask = torch.ones(1, 1, ph, pw, device=device)
            ramp = overlap * scale
            if ramp > 0:
                for r in range(ramp):
                    v = (r + 1) / (ramp + 1)
                    if y0c > 0:  mask[:, :, r, :] *= v
                    if x0c > 0:  mask[:, :, :, r] *= v
                    if y1 < h:   mask[:, :, -(r+1), :] *= v
                    if x1 < w:   mask[:, :, :, -(r+1)] *= v

            output[:, :, oy0:oy1, ox0:ox1] += sr_patch * mask
            weight[:, :, oy0:oy1, ox0:ox1] += mask

    output /= weight.clamp(min=1e-6)
    return output


# ─────────────────────────────────────────────────────────────────────────────
# High-level pipeline class
# ─────────────────────────────────────────────────────────────────────────────

class SuperResPipeline:
    """
    End-to-end super-resolution pipeline for stitched images.

    Example:
        pipe = SuperResPipeline.from_pretrained("weights/RealESRGAN_x4plus.pth", scale=4)
        result = pipe.upscale("stitched_result.jpg", tile=512, fix_exposure=True)
        result.save("stitched_4x.png")
    """

    def __init__(self, generator: RRDBGenerator, scale: int = 4, half: bool = True):
        self.scale = scale
        self.half = half and torch.cuda.is_available()
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.generator = generator.eval().to(self.device)
        if self.half:
            self.generator = self.generator.half()

    @classmethod
    def from_pretrained(cls, ckpt_path: str, scale: int = 4, n_rrdb: int = 23) -> 'SuperResPipeline':
        """Load a Real-ESRGAN compatible checkpoint."""
        model = RRDBGenerator(in_ch=3, nf=64, n_rrdb=n_rrdb, scale=scale)
        state = torch.load(ckpt_path, map_location='cpu')
        # Handle both raw state_dict and {'params_ema': ...} checkpoint formats.
        if 'params_ema' in state:
            state = state['params_ema']
        elif 'params' in state:
            state = state['params']
        model.load_state_dict(state, strict=True)
        return cls(model, scale)

    def upscale(
        self,
        image_path: str,
        tile: int = 512,
        overlap: int = 32,
        fix_exposure: bool = True,
        seam_mask_path: Optional[str] = None,
    ) -> Image.Image:
        """
        Upscale a stitched image.

        Args:
            image_path:       Path to input stitched image (.jpg or .png).
            tile:             Tile size in LR pixels for VRAM-safe tiling.
            overlap:          Tile overlap in LR pixels.
            fix_exposure:     Apply CLAHE exposure normalisation before SR.
            seam_mask_path:   Optional seam mask to guide seam-aware processing.

        Returns:
            PIL Image of the super-resolved output.
        """
        img_bgr = cv2.imread(image_path)
        if img_bgr is None:
            raise FileNotFoundError(f"Cannot open image: {image_path}")

        if fix_exposure:
            img_bgr = normalise_exposure(img_bgr)

        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        t = torch.from_numpy(img_rgb.transpose(2, 0, 1)).unsqueeze(0)   # (1, 3, H, W)
        if self.half:
            t = t.half()

        sr_tensor = tile_inference(self.generator, t, tile, overlap, self.scale, self.device)
        sr_np = sr_tensor.squeeze(0).float().clamp(0, 1).permute(1, 2, 0).cpu().numpy()
        sr_uint8 = (sr_np * 255).round().astype(np.uint8)
        return Image.fromarray(sr_uint8)

    def compute_metrics(self, sr: np.ndarray, hr: np.ndarray) -> dict:
        """Compute PSNR and SSIM between SR output and HR reference."""
        from skimage.metrics import peak_signal_noise_ratio, structural_similarity
        psnr = peak_signal_noise_ratio(hr, sr, data_range=255)
        ssim = structural_similarity(hr, sr, channel_axis=2, data_range=255)
        return {'psnr': round(float(psnr), 3), 'ssim': round(float(ssim), 4)}


# ─────────────────────────────────────────────────────────────────────────────
# GAN training loop (condensed)
# ─────────────────────────────────────────────────────────────────────────────

class SuperResTrainer:
    """
    GAN training wrapper.

    Loss components:
      L_pixel    — L1 between SR and HR (weight λ_pix = 1.0)
      L_perc     — VGG perceptual loss on conv3_4 features (λ_perc = 1.0)
      L_adv      — Relativistic GAN adversarial loss (λ_adv = 0.1)
      L_seam     — Seam-aware loss on stitch boundaries (λ_seam = 0.5)
    """

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        self.G = RRDBGenerator(**cfg.get('generator', {})).to(self.device)
        self.D = UNetDiscriminator().to(self.device)
        self.seam_loss = SeamAwareLoss(seam_weight=cfg.get('seam_weight', 3.0))

        self.opt_G = torch.optim.Adam(self.G.parameters(), lr=cfg.get('lr_g', 1e-4), betas=(0.9, 0.99))
        self.opt_D = torch.optim.Adam(self.D.parameters(), lr=cfg.get('lr_d', 1e-4), betas=(0.9, 0.99))

        # Cosine annealing LR schedule.
        self.sched_G = torch.optim.lr_scheduler.CosineAnnealingLR(
            self.opt_G, T_max=cfg.get('epochs', 300), eta_min=1e-7
        )
        self.sched_D = torch.optim.lr_scheduler.CosineAnnealingLR(
            self.opt_D, T_max=cfg.get('epochs', 300), eta_min=1e-7
        )

        # Perceptual loss uses VGG16 features (frozen).
        self._vgg = self._build_vgg()

    def _build_vgg(self) -> nn.Module:
        import torchvision.models as tvm
        vgg = tvm.vgg16(pretrained=True).features[:23].eval().to(self.device)
        for p in vgg.parameters():
            p.requires_grad = False
        return vgg

    def perceptual_loss(self, sr: torch.Tensor, hr: torch.Tensor) -> torch.Tensor:
        return F.l1_loss(self._vgg(sr), self._vgg(hr))

    def train_step(self, lr: torch.Tensor, hr: torch.Tensor, seam_mask=None) -> dict:
        """One gradient step for both G and D."""
        lr, hr = lr.to(self.device), hr.to(self.device)

        # ── Generator forward ─────────────────────────────────────────────────
        sr = self.G(lr)

        # ── Discriminator update ──────────────────────────────────────────────
        self.opt_D.zero_grad()
        real_logit = self.D(hr)
        fake_logit = self.D(sr.detach())
        # Relativistic average GAN loss.
        d_loss = (
            F.binary_cross_entropy_with_logits(real_logit - fake_logit.mean(), torch.ones_like(real_logit))
            + F.binary_cross_entropy_with_logits(fake_logit - real_logit.mean(), torch.zeros_like(fake_logit))
        ) * 0.5
        d_loss.backward()
        self.opt_D.step()

        # ── Generator update ──────────────────────────────────────────────────
        self.opt_G.zero_grad()
        fake_logit2 = self.D(sr)
        real_logit2 = self.D(hr).detach()
        g_adv = (
            F.binary_cross_entropy_with_logits(fake_logit2 - real_logit2.mean(), torch.ones_like(fake_logit2))
            + F.binary_cross_entropy_with_logits(real_logit2 - fake_logit2.mean(), torch.zeros_like(real_logit2))
        ) * 0.5

        g_pixel = F.l1_loss(sr, hr)
        g_perc = self.perceptual_loss(sr, hr)
        g_seam = self.seam_loss(sr, hr, seam_mask)

        g_loss = g_pixel + g_perc + 0.1 * g_adv + 0.5 * g_seam
        g_loss.backward()
        self.opt_G.step()

        return {
            'g_total': g_loss.item(),
            'g_pixel': g_pixel.item(),
            'g_perc':  g_perc.item(),
            'g_adv':   g_adv.item(),
            'g_seam':  g_seam.item(),
            'd_loss':  d_loss.item(),
        }
