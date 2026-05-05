"""YOLOv8 object detection (Ultralytics). Safe import when `requirements-ml.txt` is not installed."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    import torch
except ImportError:
    torch = None  # type: ignore[assignment]


@dataclass
class Detection:
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]


def yolo_backend_available() -> bool:
    try:
        import ultralytics  # noqa: F401

        return True
    except ImportError:
        return False


class YOLODetectionService:
    """YOLO v8 — matches EDGE_READER_DEEP_LEARNING_MODELS.md pipeline outline."""

    def __init__(self, model_name: str = "yolov8n.pt") -> None:
        if not yolo_backend_available():
            raise RuntimeError("Install ML extras: pip install -r requirements-ml.txt")
        from ultralytics import YOLO  # local import after guard

        self.device = "cuda" if torch and torch.cuda.is_available() else "cpu"
        self.model = YOLO(model_name)
        self.model.to(self.device)
        self.class_names: dict[int, str] = dict(self.model.names)

    def detect_objects(
        self,
        image: np.ndarray,
        confidence_threshold: float = 0.5,
        iou_threshold: float = 0.45,
    ) -> list[Detection]:
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Expected RGB image HxWx3")

        results = self.model.predict(
            source=image,
            conf=confidence_threshold,
            iou=iou_threshold,
            device=self.device,
            verbose=False,
        )

        detections: list[Detection] = []
        for result in results:
            boxes = result.boxes
            if boxes is None or len(boxes) == 0:
                continue
            for box in boxes:
                xyxy = box.xyxy[0].detach().cpu().numpy()
                x1, y1, x2, y2 = map(int, xyxy)
                confidence = float(box.conf[0].item())
                class_id = int(box.cls[0].item())
                class_name = self.class_names.get(class_id, str(class_id))
                detections.append(
                    Detection(
                        class_id=class_id,
                        class_name=class_name,
                        confidence=confidence,
                        bbox=(x1, y1, x2, y2),
                    )
                )
        return detections

    def get_detection_statistics(self, detections: list[Detection]) -> dict[str, Any]:
        stats: dict[str, Any] = {
            "total_detections": len(detections),
            "classes": {},
            "confidence_stats": {"mean": 0.0, "min": 0.0, "max": 0.0},
        }
        for det in detections:
            stats["classes"][det.class_name] = stats["classes"].get(det.class_name, 0) + 1
        if detections:
            confidences = [d.confidence for d in detections]
            stats["confidence_stats"]["mean"] = float(np.mean(confidences))
            stats["confidence_stats"]["min"] = float(np.min(confidences))
            stats["confidence_stats"]["max"] = float(np.max(confidences))
        return stats

    def detect_and_draw(
        self,
        image: np.ndarray,
        detections: list[Detection],
        draw_confidence: bool = True,
    ) -> np.ndarray:
        import cv2

        out = image.copy()
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            cv2.rectangle(out, (x1, y1), (x2, y2), (0, 255, 0), 2)
            label = det.class_name
            if draw_confidence:
                label += f" {det.confidence:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
            cv2.rectangle(out, (x1, y1 - th - 5), (x1 + tw, y1), (0, 255, 0), -1)
            cv2.putText(out, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        return out
