"""NeuralRecon webcam→3D API (reference dashboard + zip sources)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, File, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from app.services import neuralrecon_webcam_sessions as sessions

router = APIRouter(tags=["neuralrecon-webcam"])


class StartRequest(BaseModel):
    scene_name: str = "webcam_scene"
    camera_index: int = 0
    n_views: int = Field(default=9, ge=2, le=16)
    target_fps: float = Field(default=10.0, ge=1.0, le=30.0)


@router.post("/reconstruction/start")
async def reconstruction_start(req: StartRequest) -> dict[str, Any]:
    job = await sessions.start_session(
        req.scene_name, req.camera_index, req.n_views, req.target_fps
    )
    return {
        "session_id": job.session_id,
        "status": job.status,
        "message": f"Session started. WebSocket /api/stream/logs/{job.session_id}",
    }


@router.post("/reconstruction/stop/{session_id}")
async def reconstruction_stop(session_id: str) -> dict[str, Any]:
    job = sessions.stop_session(session_id)
    if not job:
        from fastapi import HTTPException

        raise HTTPException(404, "Session not found")
    return {"session_id": session_id, "status": job.status, "message": "Session stopped"}


@router.get("/reconstruction")
async def reconstruction_list() -> list[dict[str, Any]]:
    return sessions.list_sessions()


@router.get("/reconstruction/{session_id}")
async def reconstruction_get(session_id: str) -> dict[str, Any]:
    job = sessions.get_session(session_id)
    if not job:
        from fastapi import HTTPException

        raise HTTPException(404, "Session not found")
    return job.to_dict()


@router.get("/reconstruction/{session_id}/logs")
async def reconstruction_logs(session_id: str, tail: int = 100) -> dict[str, Any]:
    job = sessions.get_session(session_id)
    if not job:
        from fastapi import HTTPException

        raise HTTPException(404, "Session not found")
    return {"session_id": session_id, "lines": job.log_lines[-tail:]}


@router.get("/metrics/meshes")
async def metrics_meshes() -> list[dict[str, Any]]:
    return sessions.list_meshes()


@router.get("/metrics/pipeline")
async def metrics_pipeline() -> dict[str, Any]:
    return {"stages": sessions.pipeline_stages()}


@router.post("/frames/upload")
async def frames_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    """Edge device frame upload — stores under data dir for future batch recon."""
    data_dir = sessions.MESH_DIR.parent / "uploads"
    data_dir.mkdir(parents=True, exist_ok=True)
    dest = data_dir / (file.filename or "frame.jpg")
    dest.write_bytes(await file.read())
    return {"status": "ok", "path": str(dest), "bytes": dest.stat().st_size}


@router.websocket("/stream/logs/{session_id}")
async def websocket_logs(ws: WebSocket, session_id: str) -> None:
    await ws.accept()
    job = sessions.get_session(session_id)
    if not job:
        await ws.send_text(json.dumps({"type": "error", "message": "session not found"}))
        await ws.close()
        return
    last = 0
    try:
        while True:
            lines = job.log_lines
            if len(lines) > last:
                for line in lines[last:]:
                    await ws.send_text(json.dumps({"type": "log", "line": line}))
                last = len(lines)
            await ws.send_text(
                json.dumps(
                    {
                        "type": "stats",
                        "status": job.status,
                        "fragments_proc": job.fragments_proc,
                        "mesh_path": job.mesh_path,
                        "tsdf_stats": job.tsdf_stats,
                    }
                )
            )
            if job.status in ("completed", "failed"):
                break
            import asyncio

            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        pass


@router.websocket("/stream/camera")
async def websocket_camera(ws: WebSocket) -> None:
    await ws.accept()
    cap = sessions.get_capture()
    try:
        while True:
            cap.tick()
            b64 = cap.get_latest_jpeg_b64()
            if b64:
                await ws.send_text(
                    json.dumps({"type": "frame", "data": b64, "stats": cap.stats})
                )
            import asyncio

            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        pass
