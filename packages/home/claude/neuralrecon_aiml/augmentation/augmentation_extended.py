"""
augmentation_extended.py
─────────────────────────────────────────────────────────────────────────────
Extended data augmentation transforms for NeuralRecon training.
All classes follow the same dict-in / dict-out interface as
datasets/transforms.py so they can be dropped into any Compose pipeline.

New transforms:
  1. PhotometricDistortion  — brightness/contrast/saturation/hue jitter
  2. GaussianNoiseAugment   — additive Gaussian noise to simulate sensor noise
  3. DepthDropout           — randomly zero depth pixels (simulate sensor gaps)
  4. SeamSimulation         — artificially insert stitching seams to train robustness
  5. MultiScaleCrop         — random crop at multiple scales for scale invariance
  6. TemporalOrderShuffle   — shuffle frame order within a fragment (tests GRU robustness)
  7. ConfidenceMaskAugment  — randomly mask regions to force confidence learning

Compose these with the original NeuralRecon transforms:
    transforms.Compose([
        RandomRotation3D(),
        RandomTranslation3D(),
        PhotometricDistortion(brightness=0.3, contrast=0.3),
        GaussianNoiseAugment(sigma_max=0.02),
        DepthDropout(drop_prob=0.05),
        SeamSimulation(prob=0.3),
        IntrinsicsPoseToProjection(n_views, 4),
        ToTensor(),
    ])
"""

import random
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageEnhance


# ─────────────────────────────────────────────────────────────────────────────
# 1.  Photometric distortion
# ─────────────────────────────────────────────────────────────────────────────

class PhotometricDistortion:
    """
    Randomly distort brightness, contrast, saturation, and hue of all input
    images in a fragment.  Simulates varying lighting across stitched frames.

    Applied independently per image so the GRU must learn to handle
    frame-to-frame exposure changes — common in real stitched video.

    Args:
        brightness: Max brightness delta ∈ [1-b, 1+b].
        contrast:   Max contrast factor ∈ [1-c, 1+c].
        saturation: Max saturation factor.
        hue:        Max hue shift (degrees, applied via HSV).
        prob:       Probability of applying any distortion to an image.
    """

    def __init__(
        self,
        brightness: float = 0.3,
        contrast:   float = 0.3,
        saturation: float = 0.3,
        hue:        float = 18.0,
        prob:       float = 0.5,
    ):
        self.brightness = brightness
        self.contrast   = contrast
        self.saturation = saturation
        self.hue        = hue
        self.prob       = prob

    def _distort_one(self, img: Image.Image) -> Image.Image:
        """Apply random photometric distortion to a single PIL image."""
        if random.random() > self.prob:
            return img

        # Apply in random order to avoid correlation.
        ops = [
            ('brightness', self.brightness),
            ('contrast',   self.contrast),
            ('saturation', self.saturation),
        ]
        random.shuffle(ops)

        for op, strength in ops:
            factor = 1.0 + random.uniform(-strength, strength)
            if op == 'brightness':
                img = ImageEnhance.Brightness(img).enhance(factor)
            elif op == 'contrast':
                img = ImageEnhance.Contrast(img).enhance(factor)
            elif op == 'saturation':
                img = ImageEnhance.Color(img).enhance(factor)

        # Hue shift via HSV.
        if self.hue > 0 and random.random() < 0.3:
            arr = np.array(img, dtype=np.uint8)
            hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV).astype(np.int32)
            hsv[:, :, 0] = (hsv[:, :, 0] + random.randint(-int(self.hue), int(self.hue))) % 180
            img = Image.fromarray(cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB))

        return img

    def __call__(self, data: dict) -> dict:
        data['imgs'] = [self._distort_one(img) for img in data['imgs']]
        return data


# ─────────────────────────────────────────────────────────────────────────────
# 2.  Gaussian noise augmentation
# ─────────────────────────────────────────────────────────────────────────────

class GaussianNoiseAugment:
    """
    Add zero-mean Gaussian noise to RGB images to simulate camera sensor noise.

    Args:
        sigma_max: Maximum standard deviation of added noise (in [0,1] float scale).
        prob:      Probability of applying noise to any single image.
    """

    def __init__(self, sigma_max: float = 0.02, prob: float = 0.4):
        self.sigma_max = sigma_max
        self.prob      = prob

    def __call__(self, data: dict) -> dict:
        noisy_imgs = []
        for img in data['imgs']:
            if random.random() < self.prob:
                arr = np.array(img, dtype=np.float32) / 255.0
                sigma = random.uniform(0.0, self.sigma_max)
                noise = np.random.randn(*arr.shape).astype(np.float32) * sigma
                arr = np.clip(arr + noise, 0.0, 1.0)
                img = Image.fromarray((arr * 255).astype(np.uint8))
            noisy_imgs.append(img)
        data['imgs'] = noisy_imgs
        return data


# ─────────────────────────────────────────────────────────────────────────────
# 3.  Depth dropout
# ─────────────────────────────────────────────────────────────────────────────

class DepthDropout:
    """
    Randomly zero out depth pixels to simulate holes in depth sensors
    (common at reflective surfaces, transparent objects, edges).

    Args:
        drop_prob:    Fraction of valid depth pixels to zero out per frame.
        drop_pattern: 'random' (i.i.d.) or 'patch' (contiguous rectangular holes).
    """

    def __init__(self, drop_prob: float = 0.05, drop_pattern: str = 'random'):
        assert drop_pattern in ('random', 'patch')
        self.drop_prob    = drop_prob
        self.drop_pattern = drop_pattern

    def _drop_one(self, depth: np.ndarray) -> np.ndarray:
        """Zero out a fraction of valid (non-zero) depth pixels."""
        d = depth.copy()
        valid = d > 0
        n_valid = valid.sum()
        if n_valid == 0:
            return d

        if self.drop_pattern == 'random':
            valid_idx = np.argwhere(valid)
            n_drop = int(n_valid * self.drop_prob)
            if n_drop > 0:
                chosen = valid_idx[np.random.choice(len(valid_idx), n_drop, replace=False)]
                d[chosen[:, 0], chosen[:, 1]] = 0.0

        else:  # patch drop
            h, w = d.shape
            n_patches = max(1, int(n_valid * self.drop_prob / 400))
            for _ in range(n_patches):
                ph = random.randint(5, 30)
                pw = random.randint(5, 30)
                y0 = random.randint(0, max(0, h - ph))
                x0 = random.randint(0, max(0, w - pw))
                d[y0:y0+ph, x0:x0+pw] = 0.0

        return d

    def __call__(self, data: dict) -> dict:
        if 'depth' in data:
            data['depth'] = [self._drop_one(d) for d in data['depth']]
        return data


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Seam simulation
# ─────────────────────────────────────────────────────────────────────────────

class SeamSimulation:
    """
    Artificially insert stitching-like seams into input images so the
    super-resolution and reconstruction model learns to handle them.

    Randomly selects one or two vertical/horizontal bands in an image and
    applies a brightness discontinuity across the boundary, plus optional
    thin black line (1-2px) to simulate seam artefacts.

    Args:
        prob:       Probability of simulating a seam in any given image.
        n_seams:    Number of seams to insert (1 or 2).
        intensity:  Maximum brightness shift at the seam (fraction of 255).
    """

    def __init__(self, prob: float = 0.3, n_seams: int = 1, intensity: float = 0.15):
        self.prob      = prob
        self.n_seams   = n_seams
        self.intensity = intensity

    def _apply_seam(self, img: Image.Image) -> Tuple[Image.Image, np.ndarray]:
        """
        Returns the modified image and the seam mask (1 = seam pixel).
        """
        arr  = np.array(img, dtype=np.float32)
        mask = np.zeros(arr.shape[:2], dtype=np.float32)
        h, w = arr.shape[:2]

        for _ in range(self.n_seams):
            vertical = random.random() < 0.5
            if vertical:
                x = random.randint(w // 4, 3 * w // 4)
                brightness_shift = random.uniform(-self.intensity, self.intensity) * 255
                arr[:, x:] = np.clip(arr[:, x:] + brightness_shift, 0, 255)
                # Thin dark seam line.
                arr[:, x:x+1] = np.clip(arr[:, x:x+1] * 0.6, 0, 255)
                mask[:, max(0, x-1):x+2] = 1.0
            else:
                y = random.randint(h // 4, 3 * h // 4)
                brightness_shift = random.uniform(-self.intensity, self.intensity) * 255
                arr[y:] = np.clip(arr[y:] + brightness_shift, 0, 255)
                arr[y:y+1] = np.clip(arr[y:y+1] * 0.6, 0, 255)
                mask[max(0, y-1):y+2, :] = 1.0

        return Image.fromarray(arr.astype(np.uint8)), mask

    def __call__(self, data: dict) -> dict:
        new_imgs  = []
        seam_masks = []
        for img in data['imgs']:
            if random.random() < self.prob:
                img, mask = self._apply_seam(img)
                seam_masks.append(mask)
            else:
                seam_masks.append(np.zeros(np.array(img).shape[:2], dtype=np.float32))
            new_imgs.append(img)
        data['imgs']       = new_imgs
        data['seam_masks'] = seam_masks  # passed to SeamAwareLoss in training
        return data


# ─────────────────────────────────────────────────────────────────────────────
# 5.  Multi-scale random crop
# ─────────────────────────────────────────────────────────────────────────────

class MultiScaleCrop:
    """
    Randomly crop all images in a fragment at the same spatial location to a
    random scale, then resize back to the original resolution.

    All images (and intrinsics) are modified consistently so camera geometry
    remains valid.

    Args:
        scale_range: (min_scale, max_scale) as fractions of original size.
        target_size: Output size (H, W) after resize. If None, keep original.
    """

    def __init__(
        self,
        scale_range: Tuple[float, float] = (0.7, 1.0),
        target_size: Optional[Tuple[int, int]] = None,
    ):
        self.scale_range = scale_range
        self.target_size = target_size

    def __call__(self, data: dict) -> dict:
        imgs = data['imgs']
        h0, w0 = np.array(imgs[0]).shape[:2]
        scale = random.uniform(*self.scale_range)
        ch, cw = int(h0 * scale), int(w0 * scale)
        y0 = random.randint(0, h0 - ch)
        x0 = random.randint(0, w0 - cw)

        out_h = self.target_size[0] if self.target_size else h0
        out_w = self.target_size[1] if self.target_size else w0

        cropped_imgs = []
        for img in imgs:
            arr = np.array(img)
            patch = arr[y0:y0+ch, x0:x0+cw]
            resized = cv2.resize(patch, (out_w, out_h), interpolation=cv2.INTER_LINEAR)
            cropped_imgs.append(Image.fromarray(resized))
        data['imgs'] = cropped_imgs

        # Update intrinsics to reflect crop + resize.
        if 'intrinsics' in data:
            K = data['intrinsics'].copy().astype(np.float32)   # (N_views, 3, 3)
            sx = out_w / cw
            sy = out_h / ch
            K[:, 0, 0] *= sx          # scale fx
            K[:, 1, 1] *= sy          # scale fy
            K[:, 0, 2] = (K[:, 0, 2] - x0) * sx   # shift + scale cx
            K[:, 1, 2] = (K[:, 1, 2] - y0) * sy
            data['intrinsics'] = K

        if 'depth' in data:
            cropped_depth = []
            for d in data['depth']:
                patch = d[y0:y0+ch, x0:x0+cw]
                resized = cv2.resize(patch, (out_w, out_h), interpolation=cv2.INTER_NEAREST)
                cropped_depth.append(resized)
            data['depth'] = cropped_depth

        return data


# ─────────────────────────────────────────────────────────────────────────────
# 6.  Temporal order shuffle
# ─────────────────────────────────────────────────────────────────────────────

class TemporalOrderShuffle:
    """
    Randomly shuffle the temporal order of frames within a fragment.

    NeuralRecon's GRU fusion relies on sequential frame ordering. Training
    occasionally with shuffled frames forces the model to learn features that
    are less sensitive to temporal coherence — useful for out-of-order input.

    Args:
        prob: Probability of shuffling a given fragment.
    """

    def __init__(self, prob: float = 0.15):
        self.prob = prob

    def __call__(self, data: dict) -> dict:
        if random.random() > self.prob:
            return data

        n = len(data['imgs'])
        order = list(range(n))
        random.shuffle(order)

        data['imgs'] = [data['imgs'][i] for i in order]
        if 'depth' in data:
            data['depth'] = [data['depth'][i] for i in order]
        if 'intrinsics' in data:
            data['intrinsics'] = data['intrinsics'][order]
        if 'extrinsics' in data:
            data['extrinsics'] = data['extrinsics'][order]

        return data


# ─────────────────────────────────────────────────────────────────────────────
# 7.  Confidence mask augmentation
# ─────────────────────────────────────────────────────────────────────────────

class ConfidenceMaskAugment:
    """
    Randomly mask rectangular regions of input images to simulate partial
    occlusion. Forces the confidence head to predict low values in masked
    regions and teaches the model to reconstruct from partial observations.

    Args:
        n_masks:    Number of rectangular masks per image.
        mask_ratio: Maximum fraction of image area to mask.
        prob:       Probability of masking any given image.
    """

    def __init__(self, n_masks: int = 2, mask_ratio: float = 0.2, prob: float = 0.3):
        self.n_masks    = n_masks
        self.mask_ratio = mask_ratio
        self.prob       = prob

    def _mask_one(self, img: Image.Image) -> Image.Image:
        arr = np.array(img, dtype=np.uint8).copy()
        h, w = arr.shape[:2]
        for _ in range(self.n_masks):
            mh = int(h * random.uniform(0.05, self.mask_ratio / self.n_masks))
            mw = int(w * random.uniform(0.05, self.mask_ratio / self.n_masks))
            y0 = random.randint(0, max(0, h - mh))
            x0 = random.randint(0, max(0, w - mw))
            # Fill with mean colour to avoid trivial zero-detection shortcut.
            mean_col = arr.mean(axis=(0, 1)).astype(np.uint8)
            arr[y0:y0+mh, x0:x0+mw] = mean_col
        return Image.fromarray(arr)

    def __call__(self, data: dict) -> dict:
        data['imgs'] = [
            self._mask_one(img) if random.random() < self.prob else img
            for img in data['imgs']
        ]
        return data
