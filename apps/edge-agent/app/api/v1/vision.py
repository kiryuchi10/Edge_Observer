"""Vision API for KPI dashboard webcam demo."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, UploadFile
from pydantic import BaseModel

from app.services import vision_stub

router = APIRouter(prefix="/v1/vision", tags=["vision"])


@router.get("/ml-status")
async def ml_status() -> dict[str, Any]:
    return vision_stub.ml_status()


@router.post("/yolo/detect")
async def yolo_detect(
    file: UploadFile = File(...),
    conf: float = 0.45,
    iou: float = 0.45,
) -> dict[str, Any]:
    data = await file.read()
    return vision_stub.yolo_detect(data, conf=conf, iou=iou)


@router.post("/yolo/skeleton-hint")
async def yolo_skeleton_hint(
    file: UploadFile = File(...),
    conf: float = 0.35,
) -> dict[str, Any]:
    data = await file.read()
    return vision_stub.yolo_skeleton_hint(data, conf=conf)


@router.post("/maskrcnn/segment")
async def maskrcnn_segment(
    file: UploadFile = File(...),
    conf: float = 0.5,
) -> dict[str, Any]:
    data = await file.read()
    return vision_stub.maskrcnn_segment(data, conf=conf)


class InferencePayload(BaseModel):
    source: str | None = None
    model: str | None = None
    note: str | None = None
    detections: list[dict[str, Any]] | None = None


@router.post("/mongo/inference")
async def mongo_inference(payload: InferencePayload) -> dict[str, Any]:
    return vision_stub.mongo_inference(payload.model_dump(exclude_none=True))


@router.get("/stitch/info")
async def stitch_info() -> dict[str, Any]:
    from app.services import panorama_stitch

    return panorama_stitch.library_info()


@router.post("/stitch/pair")
async def stitch_pair(
    left: UploadFile = File(..., description="Left / earlier frame"),
    right: UploadFile = File(..., description="Right / later frame"),
) -> dict[str, Any]:
    from app.services import panorama_stitch

    left_bytes = await left.read()
    right_bytes = await right.read()
    return panorama_stitch.stitch_pair(left_bytes, right_bytes)
