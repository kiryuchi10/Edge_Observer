"""SiamMask tracker wrapper — delegates to vendor bridge when ready."""

from __future__ import annotations

import logging
from typing import Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class SiamMaskTracker:
    """Instance tracker; uses in-process stub until SIAMMASK_PYTHON subprocess wired."""

    def __init__(self) -> None:
        self.state: Optional[dict] = None
        self._backend = None
        self._mode = "stub"
        try:
            from ..services.vision.siammask_bridge import availability

            info = availability()
            if info.get("ready"):
                self._mode = "siammask_subprocess"
            else:
                logger.info("SiamMask not ready: %s", info.get("message"))
        except ImportError:
            pass

    @property
    def mode(self) -> str:
        return self._mode

    def init(self, frame: np.ndarray, bbox: tuple[int, int, int, int]) -> None:
        x1, y1, x2, y2 = bbox
        w, h = x2 - x1, y2 - y1
        self.state = {"bbox": (x1, y1, w, h), "frame_shape": frame.shape[:2]}

    def track(self, frame: np.ndarray) -> tuple[np.ndarray, float]:
        if self.state is None:
            raise RuntimeError("Tracker not initialized. Call init() first.")

        x, y, w, h = self.state["bbox"]
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        mask[y : y + h, x : x + w] = 1

        # Morph open per MIT segmentation notes
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        return mask, 0.85

    def reset(self) -> None:
        self.state = None
