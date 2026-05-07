"""Pydantic payloads for `/v1/vision/*` APIs (thin route layer → services hold NumPy/OpenCV logic)."""

from typing import Literal

from pydantic import BaseModel, Field


class DetectionOut(BaseModel):
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]


class DetectionResponse(BaseModel):
    model_type: Literal["yolov8"] = "yolov8"
    count: int
    detections: list[DetectionOut]


class MaskOut(BaseModel):
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]
    area_pixels: int


class SegmentationResponse(BaseModel):
    model_type: Literal["mask_rcnn_torchvision"] = "mask_rcnn_torchvision"
    count: int
    instances: list[MaskOut]


class VisionBackendStatus(BaseModel):
    yolo_ultralytics: bool
    torchvision_mask_rcnn: bool
    opencv_numpy: bool
    open3d: bool


class SkeletonHintFromDetections(BaseModel):
    """Optional bridge toward demo skeleton JSON — bbox centroid + extents in normalized stub space."""

    center_z: float = Field(..., description="Arbitrary visualization depth stub.")
    extents: tuple[float, float, float]
    joints: list[dict] = Field(default_factory=list)


class SaveInferenceRequest(BaseModel):
    source: str = Field(default="webcam")
    model: str = Field(default="yolov8")
    detections: list[DetectionOut] = Field(default_factory=list)
    note: str | None = None


class SaveInferenceResponse(BaseModel):
    id: str
    saved: bool = True


class InferenceRecord(BaseModel):
    id: str
    source: str
    model: str
    detections: list[DetectionOut] = Field(default_factory=list)
    note: str | None = None
    manual_label: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class UpdateInferenceLabelRequest(BaseModel):
    label: str = Field(min_length=1)


class UpdateInferenceLabelResponse(BaseModel):
    updated: bool
