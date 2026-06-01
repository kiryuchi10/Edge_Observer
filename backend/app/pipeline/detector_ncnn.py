"""NCNN YOLOv8 detector for Raspberry Pi 5 / ARM CPU."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass
from typing import List, Tuple

import cv2
import numpy as np

from ..recon_config import recon_settings

logger = logging.getLogger(__name__)

COCO_NAMES = [
    "person", "bicycle", "car", "motorbike", "aeroplane", "bus", "train", "truck", "boat",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
    "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack",
    "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball",
    "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket",
    "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
    "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair",
    "sofa", "pottedplant", "bed", "diningtable", "toilet", "tvmonitor", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator",
    "book", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush",
]


@dataclass
class NCNNDetection:
    id: str
    cls: str
    confidence: float
    bbox: Tuple[int, int, int, int]
    selected: bool = False


class NCNNDetector:
    def __init__(
        self,
        param_path: str | None = None,
        bin_path: str | None = None,
        input_size: int | None = None,
        conf_thresh: float = 0.45,
        nms_thresh: float = 0.50,
        num_threads: int = 4,
    ) -> None:
        self.param_path = str(param_path or recon_settings.ncnn_param)
        self.bin_path = str(bin_path or recon_settings.ncnn_bin)
        self.input_size = input_size or recon_settings.ncnn_input_size
        self.conf_thresh = conf_thresh
        self.nms_thresh = nms_thresh
        self.num_threads = num_threads
        self._mode = "ncnn"
        self.net = None
        try:
            import ncnn

            self.net = ncnn.Net()
            self.net.opt.use_vulkan_compute = False
            self.net.opt.num_threads = num_threads
            self.net.load_param(self.param_path)
            self.net.load_model(self.bin_path)
            logger.info("NCNNDetector loaded (%s)", self.param_path)
        except Exception as exc:
            self._mode = "ncnn_stub"
            logger.warning("NCNN unavailable (%s): %s", self.param_path, exc)

    @property
    def mode(self) -> str:
        return self._mode

    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        resized = cv2.resize(frame, (self.input_size, self.input_size))
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        return rgb.transpose(2, 0, 1).astype(np.float32) / 255.0

    def _postprocess(self, output: np.ndarray, orig_w: int, orig_h: int) -> List[NCNNDetection]:
        preds = output[0]
        scale_x = orig_w / self.input_size
        scale_y = orig_h / self.input_size
        boxes, scores, class_ids = [], [], []
        for i in range(preds.shape[1]):
            col = preds[:, i]
            cls_scores = col[4:]
            cls_id = int(np.argmax(cls_scores))
            conf = float(cls_scores[cls_id])
            if conf < self.conf_thresh:
                continue
            cx, cy, bw, bh = col[:4]
            x1 = int((cx - bw / 2) * scale_x)
            y1 = int((cy - bh / 2) * scale_y)
            x2 = int((cx + bw / 2) * scale_x)
            y2 = int((cy + bh / 2) * scale_y)
            boxes.append([x1, y1, x2 - x1, y2 - y1])
            scores.append(conf)
            class_ids.append(cls_id)

        indices = cv2.dnn.NMSBoxes(boxes, scores, self.conf_thresh, self.nms_thresh)
        results: List[NCNNDetection] = []
        for idx in (indices.flatten() if len(indices) else []):
            x, y, w, h = boxes[idx]
            results.append(
                NCNNDetection(
                    id=uuid.uuid4().hex[:8],
                    cls=COCO_NAMES[class_ids[idx]],
                    confidence=scores[idx],
                    bbox=(x, y, x + w, y + h),
                )
            )
        return results

    def detect(self, frame: np.ndarray) -> List[NCNNDetection]:
        if self.net is None:
            h, w = frame.shape[:2]
            return [NCNNDetection("stub01", "object", 0.72, (w // 4, h // 4, 3 * w // 4, 3 * h // 4))]

        import ncnn

        h, w = frame.shape[:2]
        inp = self._preprocess(frame)
        ex = self.net.create_extractor()
        ex.input("images", ncnn.Mat(inp))
        _, mat_out = ex.extract("output0")
        return self._postprocess(np.array(mat_out), w, h)

    async def detect_async(self, frame: np.ndarray) -> List[NCNNDetection]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self.detect, frame)

    def benchmark(self, n: int = 20) -> float:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        times = []
        for _ in range(n):
            t0 = time.perf_counter()
            self.detect(frame)
            times.append((time.perf_counter() - t0) * 1000)
        return sum(times) / len(times)
