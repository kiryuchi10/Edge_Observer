"""YOLOv8 detection wrapper with CPU stub fallback."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import List

import cv2
import numpy as np

from ..recon_config import recon_settings

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    cls: str
    confidence: float
    bbox: tuple[int, int, int, int]


class ObjectDetector:
    def __init__(self, model_path: str | None = None) -> None:
        self.model_path = model_path or recon_settings.yolo_model
        self._model = None
        self._mode = "stub"
        try:
            from ultralytics import YOLO

            self._model = YOLO(self.model_path)
            self._model.fuse()
            self._mode = "yolov8"
            logger.info("ObjectDetector: YOLOv8 loaded (%s)", self.model_path)
        except Exception as exc:
            logger.warning("ObjectDetector stub mode (install ultralytics): %s", exc)

    @property
    def mode(self) -> str:
        return self._mode

    def _detect_sync(self, frame: np.ndarray) -> List[Detection]:
        if self._model is None:
            h, w = frame.shape[:2]
            return [
                Detection("object", 0.75, (w // 4, h // 4, 3 * w // 4, 3 * h // 4)),
            ]

        results = self._model(frame, verbose=False)[0]
        out: List[Detection] = []
        for box in results.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            out.append(
                Detection(
                    cls=results.names[int(box.cls)],
                    confidence=float(box.conf),
                    bbox=(x1, y1, x2, y2),
                )
            )
        return out

    async def detect(self, frame: np.ndarray) -> List[Detection]:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._detect_sync, frame)

    async def detect_async(self, frame: np.ndarray) -> List[Detection]:
        return await self.detect(frame)

    def draw(self, frame: np.ndarray, detections: List[Detection]) -> np.ndarray:
        out = frame.copy()
        for d in detections:
            x1, y1, x2, y2 = d.bbox
            cv2.rectangle(out, (x1, y1), (x2, y2), (0, 255, 128), 2)
            cv2.putText(
                out,
                f"{d.cls} {d.confidence:.2f}",
                (x1, max(y1 - 6, 12)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 128),
                1,
            )
        return out
