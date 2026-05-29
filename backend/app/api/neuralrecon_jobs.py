"""NeuralRecon dashboard API (/api/jobs) — matches reference HTML dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services import reconstruction_job_store as store

router = APIRouter(prefix="/api", tags=["neuralrecon-jobs"])


class JobCreate(BaseModel):
    name: str = Field(..., min_length=1)
    input_path: str = Field(..., min_length=1)
    description: str | None = None


@router.get("/health")
async def jobs_health() -> dict[str, Any]:
    """Alias health for NeuralRecon + Vision3D reference dashboards."""
    try:
        from apps.edge_agent.app.services.vision_3d_pipeline import library_info

        v3d = library_info()
    except Exception:
        v3d = {"status": "stub"}
    return {
        "status": "ok",
        "message": "Backend is running (unified :8000)",
        "features": [
            "upload",
            "reconstruct",
            "modeling-command",
            "neuralrecon-jobs",
            "superres-stub",
            "gen3d-stub",
            "mcp-ready",
        ],
        "vision3d": v3d,
        "jobs_total": len(store.list_jobs()),
        "aiml_package": "packages/neuralrecon_aiml",
        "dashboards": {
            "neuralrecon": "/dashboards/neuralrecon_dashboard.html",
            "vision3d_mcp": "/dashboards/vision3d_mcp_platform_dashboard.html",
        },
    }


@router.get("/jobs")
async def list_jobs() -> list[dict[str, Any]]:
    return store.list_jobs()


@router.post("/jobs")
async def create_job(payload: JobCreate) -> dict[str, Any]:
    job = store.create_job(payload.name, payload.input_path, payload.description)
    store.schedule_job(job["job_id"])
    return job


@router.post("/jobs/upload")
async def upload_job(
    file: UploadFile = File(...),
    name: str = Form("upload-job"),
    description: str | None = Form(None),
) -> dict[str, Any]:
    suffix = Path(file.filename or "video.mp4").suffix.lower() or ".mp4"
    job = store.create_job(name, None, description)
    job_id = job["job_id"]
    dest = store.UPLOAD_DIR / f"{job_id}{suffix}"
    content = await file.read()
    dest.write_bytes(content)
    store.set_job_video_path(job_id, str(dest))
    store._append_log(job_id, f"Uploaded {file.filename} ({len(content)} bytes)")
    store.schedule_job(job_id)
    return store.get_job(job_id) or job


@router.get("/jobs/{job_id}")
async def get_job(job_id: str) -> dict[str, Any]:
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.get("/jobs/{job_id}/logs")
async def job_logs(job_id: str) -> dict[str, list[str]]:
    if not store.get_job(job_id):
        raise HTTPException(404, "Job not found")
    return {"lines": store.get_logs(job_id)}


@router.get("/jobs/{job_id}/metrics")
async def job_metrics(job_id: str) -> dict[str, Any]:
    if not store.get_job(job_id):
        raise HTTPException(404, "Job not found")
    return store.get_metrics(job_id)


@router.get("/jobs/{job_id}/mesh")
async def job_mesh(job_id: str) -> FileResponse:
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    mesh = job.get("mesh_path")
    if not mesh or not Path(mesh).exists():
        raise HTTPException(404, "Mesh not ready")
    path = Path(mesh)
    media = {
        ".obj": "model/obj",
        ".ply": "model/ply",
        ".stl": "model/stl",
        ".glb": "model/gltf-binary",
    }.get(path.suffix.lower(), "application/octet-stream")
    return FileResponse(path=str(path), media_type=media, filename=path.name)
