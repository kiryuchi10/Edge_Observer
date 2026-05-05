"""Vision / DL inference routes — logic in `app.services.*`; routes stay thin."""

from __future__ import annotations

import threading
from typing import Optional

import numpy as np
from fastapi import APIRouter, File, HTTPException, UploadFile

from ..services import vision_schemas as vs
from ..services.maskrcnn_segmentation_service import (
    MaskRCNNService,
    maskrcnn_backend_available,
)
from ..services.sfm_3d_reconstruction_service import open3d_available, sfm_opencv_available
from ..services.yolo_detection_service import YOLODetectionService, yolo_backend_available

router = APIRouter()

_yolo_lock = threading.Lock()
_mask_lock = threading.Lock()
_yolo_svc: Optional[YOLODetectionService] = None
_mask_svc: Optional[MaskRCNNService] = None


def _decode_upload(file: UploadFile) -> np.ndarray:
    import cv2

    raw = file.file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="empty file")
    arr = np.frombuffer(raw, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise HTTPException(status_code=400, detail="could not decode image")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def _get_yolo() -> YOLODetectionService:
    global _yolo_svc
    if not yolo_backend_available():
        raise HTTPException(
            status_code=503,
            detail="YOLO backend missing — pip install -r requirements-ml.txt",
        )
    with _yolo_lock:
        if _yolo_svc is None:
            _yolo_svc = YOLODetectionService()
        return _yolo_svc


def _get_maskrcnn() -> MaskRCNNService:
    global _mask_svc
    if not maskrcnn_backend_available():
        raise HTTPException(
            status_code=503,
            detail="torchvision missing — pip install -r requirements-ml.txt",
        )
    with _mask_lock:
        if _mask_svc is None:
            _mask_svc = MaskRCNNService()
        return _mask_svc


def _detections_to_skeleton_stub(detections: list) -> vs.SkeletonHintFromDetections:
    if not detections:
        return vs.SkeletonHintFromDetections(
            center_z=-0.4,
            extents=(0.08, 0.08, 0.03),
            joints=[],
        )
    best = max(detections, key=lambda d: d.confidence)
    x1, y1, x2, y2 = best.bbox
    cx_px = (x1 + x2) / 2.0
    cy_px = (y1 + y2) / 2.0
    w_px = float(x2 - x1)
    h_px = float(y2 - y1)
    scale = 0.003
    joints = [
        {"id": "det_root", "x": 0.0, "y": 0.0, "z": -0.4},
        {
            "id": "bbox_tl",
            "x": -(w_px * scale / 2),
            "y": (h_px * scale / 2),
            "z": -0.38,
        },
        {
            "id": "bbox_br",
            "x": (w_px * scale / 2),
            "y": -(h_px * scale / 2),
            "z": -0.38,
        },
    ]
    return vs.SkeletonHintFromDetections(
        center_z=-0.42 + min(0.02, (cx_px + cy_px) * 1e-5),
        extents=(w_px * scale, h_px * scale, 0.04),
        joints=joints,
    )


@router.get("/ml-status", response_model=vs.VisionBackendStatus)
async def ml_status() -> vs.VisionBackendStatus:
    return vs.VisionBackendStatus(
        yolo_ultralytics=yolo_backend_available(),
        torchvision_mask_rcnn=maskrcnn_backend_available(),
        opencv_numpy=sfm_opencv_available(),
        open3d=open3d_available(),
    )


@router.post("/yolo/detect", response_model=vs.DetectionResponse)
async def yolo_detect(
    file: UploadFile = File(...),
    conf: float = 0.5,
    iou: float = 0.45,
) -> vs.DetectionResponse:
    rgb = _decode_upload(file)
    yolo = _get_yolo()
    dets = yolo.detect_objects(rgb, confidence_threshold=conf, iou_threshold=iou)
    return vs.DetectionResponse(
        count=len(dets),
        detections=[
            vs.DetectionOut(
                class_id=d.class_id,
                class_name=d.class_name,
                confidence=d.confidence,
                bbox=d.bbox,
            )
            for d in dets
        ],
    )


@router.post("/maskrcnn/segment", response_model=vs.SegmentationResponse)
async def maskrcnn_segment(
    file: UploadFile = File(...),
    conf: float = 0.5,
) -> vs.SegmentationResponse:
    rgb = _decode_upload(file)
    m = _get_maskrcnn()
    segs = m.segment_objects(rgb, confidence_threshold=conf)
    return vs.SegmentationResponse(
        count=len(segs),
        instances=[
            vs.MaskOut(
                class_id=s.class_id,
                class_name=s.class_name,
                confidence=s.confidence,
                bbox=s.bbox,
                area_pixels=s.area_pixels,
            )
            for s in segs
        ],
    )


@router.post("/yolo/skeleton-hint", response_model=vs.SkeletonHintFromDetections)
async def yolo_skeleton_hint(
    file: UploadFile = File(...),
    conf: float = 0.35,
) -> vs.SkeletonHintFromDetections:
    """Map strongest YOLO box to coarse joint hints for front-end skeleton viewers."""
    rgb = _decode_upload(file)
    yolo = _get_yolo()
    dets = yolo.detect_objects(rgb, confidence_threshold=conf)
    return _detections_to_skeleton_stub(dets)
