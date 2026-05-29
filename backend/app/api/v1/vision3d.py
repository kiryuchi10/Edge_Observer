"""Vision3D Pipeline API router.

Endpoints:
  GET  /info                           - library info
  POST /upload                         - upload video, returns job_id
  GET  /job/{job_id}                   - get job status
  POST /job/{job_id}/run               - run full pipeline for a job
  GET  /job/{job_id}/floorplan         - download 2D floorplan PNG
  GET  /job/{job_id}/object-map        - download object tracking JSON
  GET  /export/{filename}              - download OBJ/STL/PLY/GLB
  GET  /health                         - health check

Dashboard flow:
  1. POST /upload  (multipart video)  → job_id
  2. GET  /job/{job_id}               → polling until status != "running"
  3. GET  /job/{job_id}/floorplan     → PNG image
  4. GET  /job/{job_id}/object-map    → JSON tracking log
  5. GET  /export/{filename}.obj|ply|stl|glb
"""
from __future__ import annotations
import asyncio
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

router = APIRouter(prefix="/api/v1/vision3d", tags=["vision3d"])

# ── Service import ──────────────────────────────────────────────
try:
    from apps.edge_agent.app.services.vision_3d_pipeline import (
        Vision3DPipeline,
        library_info,
    )
    SERVICE_AVAILABLE = True
except Exception:
    SERVICE_AVAILABLE = False

# ── Paths ──────────────────────────────────────────────────────
UPLOAD_DIR = Path("backend/data/vision3d/uploads")
OUTPUT_DIR = Path("backend/data/vision3d/outputs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# In-memory job store (use Redis/DB in production)
_JOBS: dict[str, dict] = {}


# ── Schemas ────────────────────────────────────────────────────
def make_job(job_id: str, video_path: str) -> dict:
    return {
        "job_id": job_id,
        "status": "uploaded",
        "video_path": str(video_path),
        "result": None,
        "created_at": time.time(),
        "error": None,
    }


# ── Endpoints ──────────────────────────────────────────────────
@router.get("/info")
async def get_info() -> JSONResponse:
    if not SERVICE_AVAILABLE:
        return JSONResponse({"status": "unavailable", "note": "Install dependencies"}, status_code=503)
    return JSONResponse(library_info())


@router.post("/upload")
async def upload_video(file: UploadFile = File(...)) -> JSONResponse:
    """Upload video and create a job. Returns job_id immediately."""
    if not SERVICE_AVAILABLE:
        raise HTTPException(503, "Service unavailable")
    if not file.filename:
        raise HTTPException(400, "No filename")
    job_id = uuid.uuid4().hex[:12]
    suffix = Path(file.filename).suffix.lower()
    video_path = UPLOAD_DIR / f"{job_id}{suffix}"
    try:
        content = await file.read()
        with open(video_path, "wb") as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(500, f"Failed to save video: {e}")
    job = make_job(job_id, video_path)
    _JOBS[job_id] = job
    return JSONResponse({"job_id": job_id, "status": "uploaded", "video_path": str(video_path)})


@router.get("/job/{job_id}")
async def get_job(job_id: str) -> JSONResponse:
    if job_id not in _JOBS:
        raise HTTPException(404, "Job not found")
    return JSONResponse(_JOBS[job_id])


async def _run_pipeline(job_id: str):
    """Background pipeline runner."""
    job = _JOBS[job_id]
    job["status"] = "running"
    try:
        pipeline = Vision3DPipeline()
        result = pipeline.run(
            video_path=job["video_path"],
            output_filename=f"vision3d_{job_id}",
            max_frames=60,
            frame_step=5,
            enable_depth=True,
        )
        job["status"] = "done" if result.get("status") == "success" else "error"
        job["result"] = result
        job["error"] = result.get("message")
    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)


@router.post("/job/{job_id}/run")
async def run_pipeline(job_id: str) -> JSONResponse:
    """Trigger pipeline run in background."""
    if job_id not in _JOBS:
        raise HTTPException(404, "Job not found")
    job = _JOBS[job_id]
    if job["status"] in ("running", "done"):
        return JSONResponse({"job_id": job_id, "status": job["status"], "message": "Already scheduled"})
    asyncio.create_task(_run_pipeline(job_id))
    return JSONResponse({"job_id": job_id, "status": "running", "message": "Pipeline started"})


@router.get("/job/{job_id}/floorplan")
async def get_floorplan(job_id: str) -> FileResponse:
    if job_id not in _JOBS:
        raise HTTPException(404, "Job not found")
    job = _JOBS[job_id]
    if job["status"] != "done":
        raise HTTPException(400, f"Job not done (status={job['status']})")
    result = job.get("result", {})
    fp_path = result.get("floorplan_path")
    if not fp_path or not Path(fp_path).exists():
        raise HTTPException(404, "Floorplan not found")
    return FileResponse(path=fp_path, media_type="image/png", filename=f"{job_id}_floorplan.png")


@router.get("/job/{job_id}/object-map")
async def get_object_map(job_id: str) -> FileResponse:
    if job_id not in _JOBS:
        raise HTTPException(404, "Job not found")
    job = _JOBS[job_id]
    if job["status"] != "done":
        raise HTTPException(400, f"Job not done (status={job['status']})")
    result = job.get("result", {})
    om_path = result.get("object_map_path")
    if not om_path or not Path(om_path).exists():
        raise HTTPException(404, "Object map not found")
    return FileResponse(path=om_path, media_type="application/json", filename=f"{job_id}_object_map.json")


@router.get("/export/{filename}")
async def export_model(filename: str) -> FileResponse:
    safe = os.path.basename(filename)
    path = OUTPUT_DIR / safe
    if not path.exists():
        raise HTTPException(404, "File not found")
    suffix = path.suffix.lower()
    media = {
        ".obj": "model/obj", ".stl": "model/stl",
        ".ply": "model/ply", ".glb": "model/gltf-binary",
    }.get(suffix, "application/octet-stream")
    return FileResponse(path=str(path), media_type=media, filename=safe)


@router.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service_available": SERVICE_AVAILABLE,
        "jobs_total": len(_JOBS),
        "upload_dir": str(UPLOAD_DIR),
        "output_dir": str(OUTPUT_DIR),
    }
