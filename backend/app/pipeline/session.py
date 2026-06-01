"""Shared pipeline session state (selected target, fragment buffer)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from ..recon_config import recon_settings
from .reconstructor import Fragment


@dataclass
class PipelineSession:
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    selected_bbox: tuple[int, int, int, int] | None = None
    selected_cls: str = "object"
    last_mesh_id: str | None = None
    last_glb_path: str | None = None
    tracker_initialized: bool = False

    def reset_tracking(self) -> None:
        self.tracker_initialized = False


_session = PipelineSession()
_fragment = Fragment(n_target=recon_settings.fragment_size)


def get_session() -> PipelineSession:
    return _session


def get_fragment() -> Fragment:
    return _fragment


def select_object(cls: str, bbox: list[int]) -> PipelineSession:
    s = get_session()
    s.selected_cls = cls
    s.selected_bbox = (bbox[0], bbox[1], bbox[2], bbox[3])
    s.reset_tracking()
    _fragment.keyframes.clear()
    return s


def status_dict() -> dict[str, Any]:
    s = get_session()
    frag = get_fragment()
    return {
        "session_id": s.session_id,
        "selected": s.selected_bbox is not None,
        "selected_cls": s.selected_cls,
        "selected_bbox": list(s.selected_bbox) if s.selected_bbox else None,
        "fragment_frames": len(frag.keyframes),
        "fragment_target": frag.n_target,
        "last_mesh_id": s.last_mesh_id,
        "tracker_initialized": s.tracker_initialized,
    }
