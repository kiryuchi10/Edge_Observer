"""
backend/app/api/reconstruction.py
REST endpoints for managing reconstruction sessions.
"""

import asyncio
import uuid
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from app.services.webcam_service import WebcamCaptureService
from app.services.reconstruction_worker import ReconstructionWorker, ReconJob
from app.api import stream as stream_api

router = APIRouter()

# Session registry.
_sessions: dict = {}
_captures: dict = {}
_workers:  dict = {}


# ── Request/response models ───────────────────────────────────────────────────

class StartRequest(BaseModel):
    scene_name:   str = "webcam_scene"
    camera_index: int = 0
    n_views:      int = 9
    target_fps:   float = 10.0


class SessionResponse(BaseModel):
    session_id: str
    status:     str
    message:    str


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/start", response_model=SessionResponse)
async def start_reconstruction(req: StartRequest, bg: BackgroundTasks):
    """
    Start a new reconstruction session.
    Opens webcam, starts pose tracking, and begins feeding fragments to NeuralRecon.
    """
    session_id = uuid.uuid4().hex[:10]
    job = ReconJob(session_id=session_id, scene_name=req.scene_name)
    job.status = "running"

    stream_api.register_job(session_id, job)
    _sessions[session_id] = job

    # Worker — loads model and processes fragments.
    worker = ReconstructionWorker(
        job=job,
        on_mesh_ready=lambda sid, path: job.log(f"Mesh ready: {path}"),
    )
    _workers[session_id] = worker

    # Webcam capture — emits fragments to worker.
    def on_fragment(frag):
        asyncio.run(asyncio.coroutine(lambda: worker.process_fragment(frag))())

    cap = WebcamCaptureService(
        camera_index=req.camera_index,
        on_fragment=lambda frag: _process_fragment_sync(worker, frag),
        n_views=req.n_views,
        target_fps=req.target_fps,
        scene_name=req.scene_name,
    )
    _captures[session_id] = cap
    stream_api.set_capture_service(cap)

    # Load model + start capture in background.
    bg.add_task(_run_session, session_id, worker, cap, job)

    return SessionResponse(
        session_id=session_id,
        status="running",
        message=f"Session started. Connect WebSocket /api/stream/logs/{session_id}",
    )


def _process_fragment_sync(worker, frag):
    """Synchronous fragment processing for the capture thread callback."""
    import torch
    with torch.no_grad():
        worker.process_fragment(frag)


async def _run_session(session_id, worker, cap, job):
    """Background task: load model then start capture."""
    try:
        worker.load_model()
        cap.start()
        job.log("Webcam capture started. Processing fragments...")
    except Exception as e:
        job.status = "failed"
        job.error  = str(e)
        job.log(f"Session startup error: {e}")


@router.post("/stop/{session_id}", response_model=SessionResponse)
async def stop_reconstruction(session_id: str):
    """Stop a running session and finalise the mesh."""
    job = _sessions.get(session_id)
    if not job:
        raise HTTPException(404, "Session not found")

    cap = _captures.get(session_id)
    if cap:
        cap.stop()

    job.status = "completed"
    job.log("Session stopped by user.")

    return SessionResponse(session_id=session_id, status="completed", message="Session stopped")


@router.get("/{session_id}")
async def get_session(session_id: str):
    """Return full session metadata."""
    job = _sessions.get(session_id)
    if not job:
        raise HTTPException(404, "Session not found")
    return job.to_dict()


@router.get("/")
async def list_sessions():
    """List all sessions."""
    return [j.to_dict() for j in _sessions.values()]


@router.get("/{session_id}/logs")
async def get_logs(session_id: str, tail: int = 100):
    """Return recent log lines for a session."""
    job = _sessions.get(session_id)
    if not job:
        raise HTTPException(404, "Session not found")
    return {"session_id": session_id, "lines": job.log_lines[-tail:]}
