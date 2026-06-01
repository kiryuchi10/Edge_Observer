"""Append-only pipeline log for Recon3D dashboard."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Literal

LogLevel = Literal["INFO", "WARN", "ERROR"]

_MAX = 200
_logs: deque[dict] = deque(maxlen=_MAX)


@dataclass
class LogLine:
    time: str
    level: LogLevel
    message: str


def _ts() -> str:
    return time.strftime("%H:%M:%S")


def pipeline_log(message: str, level: LogLevel = "INFO") -> None:
    _logs.appendleft({"time": _ts(), "level": level, "message": message})


def pipeline_logs(limit: int = 50) -> list[dict]:
    return list(_logs)[:limit]
