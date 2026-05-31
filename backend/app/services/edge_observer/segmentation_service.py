"""Segmentation stub — returns fixture-shaped masks."""

from __future__ import annotations

import uuid
from typing import Any


def run_segmentation(frame_id: str, mode: str = "auto") -> dict[str, Any]:
    mask_id = f"mask_{uuid.uuid4().hex[:8]}"
    return {
        "frame_id": frame_id,
        "mode": mode,
        "masks": [
            {
                "mask_id": mask_id,
                "class_name": "face" if mode in ("face", "auto") else "object",
                "confidence": 0.91,
                "bbox": [120, 80, 240, 260],
                "area": 32000,
                "centroid": [210, 180],
            }
        ],
    }
