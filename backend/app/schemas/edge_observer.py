"""Pydantic schemas for Edge Observer 3D reconstruction API."""

from __future__ import annotations

from typing import Any

from typing import Literal

from pydantic import BaseModel, Field


class SegmentationRunRequest(BaseModel):
    frame_id: str
    mode: Literal["object", "face", "person", "auto"] = "auto"


class SelectionCreateRequest(BaseModel):
    frame_id: str
    mask_id: str
    label: str = "selected_target"


class StartSelectedRequest(BaseModel):
    target_id: str
    mode: Literal["demo", "open3d", "tsdf", "neuralrecon"] = "demo"
    min_views: int = Field(default=2, ge=2, le=32)


class MeshFilterRequest(BaseModel):
    min_support: int = Field(default=2, ge=1, le=8)


class MeshArtifactResponse(BaseModel):
    mesh_id: str
    format: str
    vertices: int = 0
    faces: int = 0
    quality_score: float = 0.0
    download_url: str | None = None
    source: str = "fixture"


class GenericResponse(BaseModel):
    status: str
    message: str | None = None
    data: dict[str, Any] | None = None
