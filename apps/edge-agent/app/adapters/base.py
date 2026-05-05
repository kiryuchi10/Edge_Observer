from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class FramePacket:
    device_id: str
    width: int
    height: int
    format: str
    meta: dict[str, Any]


class SensorAdapter(ABC):
    """Hardware/camera/sensor adapter contract (Phase 3)."""

    @abstractmethod
    def read_frame(self) -> Optional[FramePacket]:
        """Return a single frame metadata packet (image bytes optional for MVP)."""
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        raise NotImplementedError
