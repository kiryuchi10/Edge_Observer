"""In-memory target / session registry for demo mode."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class TargetTrack:
    target_id: str
    label: str
    frame_id: str
    mask_id: str
    status: str = "tracking"
    observations: int = 0
    accepted_views: int = 0
    quality_score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ReconstructionSession:
    session_id: str
    target_id: str
    mode: str
    status: str = "running"
    stages: list[dict[str, Any]] = field(default_factory=list)
    atlas: dict[str, Any] | None = None
    mesh_stats: dict[str, Any] | None = None
    overlap_graph: dict[str, Any] | None = None


_current_target: TargetTrack | None = None
_tracks: dict[str, TargetTrack] = {}
_sessions: dict[str, ReconstructionSession] = {}


def create_target(frame_id: str, mask_id: str, label: str) -> TargetTrack:
    global _current_target
    target_id = f"target_{uuid.uuid4().hex[:8]}"
    track = TargetTrack(
        target_id=target_id,
        label=label,
        frame_id=frame_id,
        mask_id=mask_id,
        observations=24,
        accepted_views=9,
        quality_score=82.5,
    )
    _tracks[target_id] = track
    _current_target = track
    return track


def get_current_target() -> TargetTrack | None:
    return _current_target


def get_track(target_id: str) -> TargetTrack | None:
    return _tracks.get(target_id)


def list_tracks() -> list[TargetTrack]:
    return list(_tracks.values())


def save_session(session: ReconstructionSession) -> None:
    _sessions[session.session_id] = session


def get_session(session_id: str) -> ReconstructionSession | None:
    return _sessions.get(session_id)
