"""Threaded capture + inference callback queue (real-time pipeline shell)."""

from __future__ import annotations

import queue
import threading
import time
from collections.abc import Callable
from typing import Any, Optional

import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None  # type: ignore[assignment]


def video_opencv_available() -> bool:
    return cv2 is not None


class RealtimeVideoProcessor:
    def __init__(
        self,
        camera_source: int | str = 0,
        fps_target: int = 30,
        buffer_size: int = 5,
    ) -> None:
        if cv2 is None:
            raise RuntimeError("OpenCV required for RealtimeVideoProcessor")
        self.cap = cv2.VideoCapture(camera_source)
        self.fps_target = fps_target
        self.frame_time = 1.0 / max(fps_target, 1)
        self.frame_queue: queue.Queue = queue.Queue(maxsize=buffer_size)
        self.result_queue: queue.Queue = queue.Queue()
        self.capture_thread: Optional[threading.Thread] = None
        self.process_thread: Optional[threading.Thread] = None
        self.is_running = False
        self.process_callback: Optional[Callable[[np.ndarray], Any]] = None

    def start(self, process_callback: Callable[[np.ndarray], Any]) -> None:
        self.process_callback = process_callback
        self.is_running = True
        self.capture_thread = threading.Thread(target=self._capture_frames, daemon=True)
        self.process_thread = threading.Thread(target=self._process_frames, daemon=True)
        self.capture_thread.start()
        self.process_thread.start()

    def stop(self) -> None:
        self.is_running = False
        if self.capture_thread:
            self.capture_thread.join(timeout=2.0)
        if self.process_thread:
            self.process_thread.join(timeout=2.0)
        self.cap.release()

    def _capture_frames(self) -> None:
        while self.is_running:
            ret, frame = self.cap.read()
            if not ret:
                break
            try:
                self.frame_queue.put(frame, timeout=0.1)
            except queue.Full:
                try:
                    self.frame_queue.get_nowait()
                    self.frame_queue.put(frame, timeout=0.1)
                except (queue.Empty, queue.Full):
                    pass
            time.sleep(self.frame_time)

    def _process_frames(self) -> None:
        while self.is_running:
            try:
                frame = self.frame_queue.get(timeout=1.0)
            except queue.Empty:
                continue
            if self.process_callback:
                result = self.process_callback(frame)
                self.result_queue.put(
                    {"frame": frame, "result": result, "timestamp": time.time()}
                )

    def get_result(self, timeout: float = 0.1) -> Optional[dict]:
        try:
            return self.result_queue.get(timeout=timeout)
        except queue.Empty:
            return None
