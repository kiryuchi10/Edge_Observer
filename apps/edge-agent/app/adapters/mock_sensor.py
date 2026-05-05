from __future__ import annotations

from .base import FramePacket, SensorAdapter


class MockCameraAdapter(SensorAdapter):
    """Deterministic mock for local dev without physical camera."""

    def __init__(self, device_id: str = "mock-cam-1") -> None:
        self._device_id = device_id
        self._n = 0

    def read_frame(self) -> FramePacket:
        self._n += 1
        return FramePacket(
            device_id=self._device_id,
            width=640,
            height=480,
            format="mock-rgb",
            meta={"frame_index": self._n},
        )

    def close(self) -> None:
        return None
