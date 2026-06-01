"""Pydantic schemas — MASTER_PROMPT_3D_RECON pipeline."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DetectionOut(BaseModel):
    cls: str
    confidence: float
    bbox: list[int]


class StreamFrameIn(BaseModel):
    frame: str
    timestamp: float | None = None


class SelectObjectRequest(BaseModel):
    cls: str = "object"
    bbox: list[int] = Field(min_length=4, max_length=4)


class BlenderPushResponse(BaseModel):
    success: bool
    mesh_id: str | None = None
    message: str | None = None


class PipelineStatusOut(BaseModel):
    phase: str
    selected: bool
    fragment_frames: int
    fragment_target: int
    last_mesh_id: str | None = None
    detector: str
    segmentor: str
    reconstructor: str
