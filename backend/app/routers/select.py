"""POST /api/select-object, /api/blender/push, pipeline status."""

from __future__ import annotations

import base64

import cv2
import numpy as np
from fastapi import APIRouter, HTTPException, Request

from ..models.recon_pipeline import BlenderPushResponse, PipelineStatusOut, SelectObjectRequest
from ..pipeline.connections import connection_status
from ..pipeline.detector import ObjectDetector
from ..pipeline.exporter import MeshExporter
from ..pipeline.log_buffer import pipeline_log, pipeline_logs
from ..pipeline.segmentor import SiamMaskTracker
from ..pipeline.session import get_session, select_object, status_dict
from ..recon_config import recon_settings

router = APIRouter()

_detector: ObjectDetector | None = None
_tracker: SiamMaskTracker | None = None


@router.post("/select-object")
async def select_object_endpoint(body: SelectObjectRequest, request: Request) -> dict:
    global _tracker
    session = select_object(body.cls, body.bbox)
    if _tracker is None:
        _tracker = SiamMaskTracker()
    _tracker.reset()
    session.tracker_initialized = False
    pipeline_log(f"Selected {body.cls} for tracking")
    return {
        "status": "success",
        "session_id": session.session_id,
        "bbox": list(session.selected_bbox or body.bbox),
        "message": "Send frames on WS /ws/stream; tracker inits on first frame",
    }


@router.post("/select-object/init-frame")
async def init_tracker_with_frame(body: dict) -> dict:
    """Initialize SiamMask with first base64 frame + bbox."""
    global _tracker
    b64 = body.get("frame")
    bbox = body.get("bbox")
    if not b64 or not bbox or len(bbox) != 4:
        raise HTTPException(status_code=400, detail="frame + bbox required")

    raw = base64.b64decode(b64)
    frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="invalid frame")

    if _tracker is None:
        _tracker = SiamMaskTracker()
    x1, y1, x2, y2 = bbox
    _tracker.init(frame, (x1, y1, x2, y2))
    session = get_session()
    session.tracker_initialized = True
    pipeline_log(f"SiamMask initialized ({_tracker.mode})")
    return {"status": "success", "segmentor_mode": _tracker.mode}


@router.get("/pipeline/connections")
async def pipeline_connections() -> dict:
    items = await connection_status()
    return {"items": items}


@router.get("/pipeline/logs")
async def pipeline_logs_endpoint(limit: int = 50) -> dict:
    return {"lines": pipeline_logs(limit=limit)}


@router.get("/pipeline/status", response_model=PipelineStatusOut)
async def pipeline_status() -> PipelineStatusOut:
    global _detector, _tracker
    if _detector is None:
        _detector = ObjectDetector()
    if _tracker is None:
        _tracker = SiamMaskTracker()
    s = status_dict()
    return PipelineStatusOut(
        phase="phase1" if not s["tracker_initialized"] else "phase2",
        selected=s["selected"],
        fragment_frames=s.get("fragment_frames", 0),
        fragment_target=recon_settings.fragment_size,
        last_mesh_id=s.get("last_mesh_id"),
        detector=_detector.mode,
        segmentor=_tracker.mode,
        reconstructor=recon_settings.reconstruction_mode,
    )


@router.post("/blender/push/{mesh_id}", response_model=BlenderPushResponse)
async def push_to_blender(mesh_id: str, request: Request) -> BlenderPushResponse:
    blender = request.app.state.recon_blender
    exporter = MeshExporter()
    glb = recon_settings.output_dir / f"recon_{mesh_id}.glb"
    if not glb.is_file():
        return BlenderPushResponse(success=False, mesh_id=mesh_id, message="GLB not found")
    ok = await blender.import_glb(glb)
    return BlenderPushResponse(
        success=ok,
        mesh_id=mesh_id,
        message="imported" if ok else "BlenderMCP connection failed — start addon on :9876",
    )
