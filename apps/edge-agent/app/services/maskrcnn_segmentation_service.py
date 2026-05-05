"""Mask R-CNN instance segmentation via torchvision (COCO weights)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    import torch
except ImportError:
    torch = None  # type: ignore[assignment]


@dataclass
class SegmentationResult:
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]
    mask: np.ndarray
    area_pixels: int


def maskrcnn_backend_available() -> bool:
    try:
        import torchvision  # noqa: F401

        return True
    except ImportError:
        return False


class MaskRCNNService:
    def __init__(self, pretrained: bool = True) -> None:
        if not maskrcnn_backend_available():
            raise RuntimeError("Install ML extras: pip install -r requirements-ml.txt")
        from torchvision.models.detection import (  # type: ignore[import-untyped]
            MaskRCNN_ResNet50_FPN_Weights,
            maskrcnn_resnet50_fpn,
        )

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        weights = MaskRCNN_ResNet50_FPN_Weights.DEFAULT if pretrained else None
        self.model = maskrcnn_resnet50_fpn(weights=weights)
        self.model.to(self.device)
        self.model.eval()
        cats = MaskRCNN_ResNet50_FPN_Weights.DEFAULT.meta.get("categories", [])
        self.categories: list[str] = list(cats)

    def _tensor_from_rgb(self, image: np.ndarray) -> "torch.Tensor":
        import torchvision.transforms.functional as VF

        t = VF.to_tensor(image)  # C,H,W in 0–1 float32
        return t.to(self.device)

    def segment_objects(self, image: np.ndarray, confidence_threshold: float = 0.5) -> list[SegmentationResult]:
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Expected RGB HxWx3")

        tensor = self._tensor_from_rgb(image)

        with torch.no_grad():
            predictions = self.model([tensor])

        results: list[SegmentationResult] = []
        if not predictions:
            return results
        pred = predictions[0]
        boxes = pred["boxes"]
        scores = pred["scores"]
        masks = pred["masks"]
        labels = pred["labels"]

        for i in range(len(boxes)):
            score = float(scores[i].item())
            if score < confidence_threshold:
                continue
            bbox = tuple(boxes[i].detach().cpu().numpy().astype(int).tolist())
            mask = masks[i, 0].detach().cpu().numpy() > 0.5
            lbl = int(labels[i].item())
            idx = lbl - 1 if lbl > 0 else 0
            class_name = (
                self.categories[idx] if 0 <= idx < len(self.categories) else "unknown"
            )
            results.append(
                SegmentationResult(
                    class_id=idx,
                    class_name=class_name,
                    confidence=score,
                    bbox=(
                        int(bbox[0]),
                        int(bbox[1]),
                        int(bbox[2]),
                        int(bbox[3]),
                    ),
                    mask=mask,
                    area_pixels=int(np.sum(mask)),
                )
            )

        return results

    def measure_object_dimensions(
        self,
        image: np.ndarray,
        segmentation: SegmentationResult,
        pixels_per_mm: float,
    ) -> dict[str, float]:
        import cv2

        mask = segmentation.mask.astype(np.uint8)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return {}

        contour = max(contours, key=cv2.contourArea)
        _x, _y, w, h = cv2.boundingRect(contour)

        width_mm = w / pixels_per_mm
        height_mm = h / pixels_per_mm
        area_px = float(segmentation.area_pixels)
        area_mm2 = area_px / (pixels_per_mm * pixels_per_mm)

        return {
            "width_mm": width_mm,
            "height_mm": height_mm,
            "area_mm2": area_mm2,
        }


def extract_object_region(image: np.ndarray, segmentation: SegmentationResult) -> tuple[np.ndarray, np.ndarray]:
    x1, y1, x2, y2 = segmentation.bbox
    cropped = image[y1:y2, x1:x2].copy()
    mask_cropped = segmentation.mask[y1:y2, x1:x2]
    object_only = cropped.copy()
    object_only[~mask_cropped] = [255, 255, 255]
    return object_only, mask_cropped
