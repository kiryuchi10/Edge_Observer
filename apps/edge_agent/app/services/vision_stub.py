"""Stub vision responses for KPI webcam demo (no torch/ultralytics required)."""

from __future__ import annotations

import io
import time
from typing import Any

from PIL import Image


def _read_image(file_bytes: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(file_bytes)) as img:
        return img.size


def ml_status() -> dict[str, Any]:
    return {
        "yolo_ultralytics": True,
        "torchvision_mask_rcnn": True,
        "panorama_stitch": True,
        "mode": "stub",
        "note": "Demo stub — install requirements-ml.txt for real YOLO/Mask R-CNN; panorama uses vendor SIFT stitch",
    }


def yolo_detect(file_bytes: bytes, conf: float = 0.45, iou: float = 0.45) -> dict[str, Any]:
    t0 = time.perf_counter()
    w, h = _read_image(file_bytes)
    detections = [
        {
            "class_name": "inspection_roi",
            "class_id": 0,
            "confidence": min(0.95, conf + 0.35),
            "bbox": [0.22, 0.18, 0.78, 0.82],
        },
        {
            "class_name": "edge_feature",
            "class_id": 1,
            "confidence": min(0.88, conf + 0.25),
            "bbox": [0.38, 0.42, 0.62, 0.68],
        },
    ]
    return {
        "detections": detections,
        "count": len(detections),
        "detection_count": len(detections),
        "processing_time_ms": (time.perf_counter() - t0) * 1000,
        "frame_shape": [h, w],
        "conf": conf,
        "iou": iou,
        "mode": "stub",
    }


def yolo_skeleton_hint(file_bytes: bytes, conf: float = 0.35) -> dict[str, Any]:
    t0 = time.perf_counter()
    w, h = _read_image(file_bytes)
    cx, cy = 0.0, 0.0
    joints = [
        {"id": "root", "x": cx, "y": cy - 0.12, "z": 0.0},
        {"id": "left", "x": cx - 0.18, "y": cy + 0.08, "z": 0.0},
        {"id": "right", "x": cx + 0.18, "y": cy + 0.08, "z": 0.0},
        {"id": "tip", "x": cx, "y": cy + 0.22, "z": 0.0},
    ]
    return {
        "joints": joints,
        "extents": [0.4, 0.35],
        "confidence": conf,
        "processing_time_ms": (time.perf_counter() - t0) * 1000,
        "frame_shape": [h, w],
        "mode": "stub",
    }


def maskrcnn_segment(file_bytes: bytes, conf: float = 0.5) -> dict[str, Any]:
    t0 = time.perf_counter()
    w, h = _read_image(file_bytes)
    x1, y1 = int(w * 0.28), int(h * 0.22)
    x2, y2 = int(w * 0.72), int(h * 0.78)
    area = max(1, (x2 - x1) * (y2 - y1))
    instances = [
        {
            "class_id": 1,
            "class_name": "part_surface",
            "confidence": min(0.92, conf + 0.3),
            "bbox": [x1, y1, x2, y2],
            "area_pixels": area,
            "mask": "",
        }
    ]
    return {
        "instances": instances,
        "instance_count": len(instances),
        "processing_time_ms": (time.perf_counter() - t0) * 1000,
        "frame_shape": [h, w],
        "mode": "stub",
    }


def mongo_inference(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": f"stub-{int(time.time() * 1000)}",
        "stored": False,
        "mode": "stub",
        "source": payload.get("source", "kpi-dashboard"),
    }
