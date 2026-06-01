"""Bandwidth-aware stream compression for edge → cloud transport."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np


@dataclass
class CompressionProfile:
    jpeg_quality: int = 75
    scale_factor: float = 1.0
    keyframe_interval: int = 1
    use_delta: bool = False
    max_dimension: int = 1280


class BandwidthMonitor:
    TARGET_BYTES_PER_FRAME = 25_000
    WINDOW = 30

    def __init__(self) -> None:
        self._send_times: list[float] = []
        self._byte_sizes: list[int] = []
        self._bw_bps: float = 10_000_000

    def record(self, byte_size: int, send_duration_s: float) -> None:
        self._byte_sizes.append(byte_size)
        self._send_times.append(send_duration_s)
        if len(self._byte_sizes) > self.WINDOW:
            self._byte_sizes.pop(0)
            self._send_times.pop(0)
        if self._send_times:
            avg_s = sum(self._send_times) / len(self._send_times)
            avg_b = sum(self._byte_sizes) / len(self._byte_sizes)
            if avg_s > 0:
                self._bw_bps = avg_b / avg_s

    @property
    def bw_mbps(self) -> float:
        return self._bw_bps / 1_000_000

    def recommended_profile(self) -> CompressionProfile:
        mbps = self.bw_mbps
        if mbps >= 8:
            return CompressionProfile(jpeg_quality=80, scale_factor=1.0, keyframe_interval=1)
        if mbps >= 4:
            return CompressionProfile(jpeg_quality=65, scale_factor=0.75, keyframe_interval=1)
        if mbps >= 2:
            return CompressionProfile(jpeg_quality=55, scale_factor=0.5, keyframe_interval=1, use_delta=True)
        return CompressionProfile(
            jpeg_quality=40, scale_factor=0.5, keyframe_interval=3, use_delta=True, max_dimension=640
        )


class FrameEncoder:
    def __init__(self) -> None:
        self.bw = BandwidthMonitor()
        self._prev_frame: Optional[np.ndarray] = None
        self._frame_count: int = 0

    def encode(
        self,
        frame: np.ndarray,
        profile: Optional[CompressionProfile] = None,
    ) -> Tuple[str, bool]:
        if profile is None:
            profile = CompressionProfile()

        self._frame_count += 1
        if self._frame_count % profile.keyframe_interval != 0:
            return "", True

        if profile.scale_factor < 1.0 or max(frame.shape[:2]) > profile.max_dimension:
            h, w = frame.shape[:2]
            new_w = int(w * profile.scale_factor)
            new_h = int(h * profile.scale_factor)
            longest = max(new_w, new_h)
            if longest > profile.max_dimension:
                factor = profile.max_dimension / longest
                new_w = int(new_w * factor)
                new_h = int(new_h * factor)
            frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        if profile.use_delta and self._prev_frame is not None:
            prev_resized = cv2.resize(self._prev_frame, (frame.shape[1], frame.shape[0]))
            diff = np.abs(frame.astype(np.int16) - prev_resized.astype(np.int16))
            changed = diff.max(axis=2) > 15
            frame_enc = frame.copy()
            frame_enc[~changed] = 0
        else:
            frame_enc = frame

        self._prev_frame = frame.copy()
        _, buf = cv2.imencode(".jpg", frame_enc, [cv2.IMWRITE_JPEG_QUALITY, profile.jpeg_quality])
        return base64.b64encode(buf).decode(), False

    def encode_mask(self, mask: np.ndarray, quality: int = 60) -> str:
        mask_img = (mask * 255).astype(np.uint8)
        _, buf = cv2.imencode(".png", mask_img, [cv2.IMWRITE_PNG_COMPRESSION, 6])
        return base64.b64encode(buf).decode()
