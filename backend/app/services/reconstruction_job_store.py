"""Shared reconstruction job store (NeuralRecon dashboard + Vision3D pipeline)."""

from __future__ import annotations

import asyncio
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
JOBS_ROOT = REPO_ROOT / "backend" / "data" / "reconstruction_jobs"
UPLOAD_DIR = JOBS_ROOT / "uploads"
OUTPUT_DIR = JOBS_ROOT / "outputs"
LOG_DIR = JOBS_ROOT / "logs"

for _d in (JOBS_ROOT, UPLOAD_DIR, OUTPUT_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

_JOBS: dict[str, dict[str, Any]] = {}
_LOGS: dict[str, list[str]] = {}


def _iso(ts: float | None) -> str | None:
    if ts is None:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _append_log(job_id: str, line: str) -> None:
    _LOGS.setdefault(job_id, []).append(line)
    log_file = LOG_DIR / f"{job_id}.log"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def _public_job(raw: dict[str, Any]) -> dict[str, Any]:
    status_map = {
        "uploaded": "queued",
        "queued": "queued",
        "running": "running",
        "done": "completed",
        "completed": "completed",
        "error": "failed",
        "failed": "failed",
    }
    st = status_map.get(raw.get("status", "queued"), raw.get("status", "queued"))
    mesh = raw.get("mesh_path")
    return {
        "job_id": raw["job_id"],
        "name": raw.get("name", raw["job_id"]),
        "status": st,
        "description": raw.get("description"),
        "input_path": raw.get("input_path"),
        "created_at": _iso(raw.get("created_at")),
        "started_at": _iso(raw.get("started_at")),
        "finished_at": _iso(raw.get("finished_at")),
        "mesh_path": mesh,
        "error": raw.get("error"),
        "aiml_modules": raw.get("aiml_modules", []),
    }


def list_jobs() -> list[dict[str, Any]]:
    return [_public_job(j) for j in sorted(_JOBS.values(), key=lambda x: x.get("created_at", 0), reverse=True)]


def get_job(job_id: str) -> dict[str, Any] | None:
    raw = _JOBS.get(job_id)
    return _public_job(raw) if raw else None


def get_logs(job_id: str, tail: int = 200) -> list[str]:
    lines = _LOGS.get(job_id, [])
    if not lines and (LOG_DIR / f"{job_id}.log").exists():
        lines = (LOG_DIR / f"{job_id}.log").read_text(encoding="utf-8", errors="replace").splitlines()
    return lines[-tail:]


def get_metrics(job_id: str) -> dict[str, Any]:
    lines = get_logs(job_id, tail=500)
    low = [ln.lower() for ln in lines]
    return {
        "log_lines": len(lines),
        "mesh_available": bool(_JOBS.get(job_id, {}).get("mesh_path")),
        "error_mentions": sum(1 for ln in low if "error" in ln or "exception" in ln),
        "warning_mentions": sum(1 for ln in low if "warn" in ln),
    }


def create_job(name: str, input_path: str | None, description: str | None = None) -> dict[str, Any]:
    job_id = uuid.uuid4().hex[:12]
    now = time.time()
    raw = {
        "job_id": job_id,
        "name": name or job_id,
        "status": "queued",
        "description": description,
        "input_path": input_path,
        "video_path": input_path,
        "created_at": now,
        "started_at": None,
        "finished_at": None,
        "mesh_path": None,
        "error": None,
        "aiml_modules": ["vision3d_pipeline", "neuralrecon_aiml_stub"],
        "result": None,
    }
    _JOBS[job_id] = raw
    _LOGS[job_id] = []
    _append_log(job_id, f"[{datetime.now().isoformat()}] Job created: {name}")
    if input_path:
        _append_log(job_id, f"Input path: {input_path}")
    return _public_job(raw)


async def run_job_async(job_id: str) -> None:
    raw = _JOBS.get(job_id)
    if not raw or raw["status"] == "running":
        return

    raw["status"] = "running"
    raw["started_at"] = time.time()
    _append_log(job_id, "Pipeline started (Vision3D + NeuralRecon AIML reference modules)")

    video_path = raw.get("video_path") or raw.get("input_path")
    if not video_path or not Path(video_path).exists():
        _append_log(job_id, "WARN: input path missing — running synthetic stub reconstruction")
        await asyncio.sleep(1.2)
        stub_mesh = OUTPUT_DIR / f"{job_id}_stub.obj"
        stub_mesh.write_text(
            "# stub mesh\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n",
            encoding="utf-8",
        )
        raw["mesh_path"] = str(stub_mesh)
        raw["status"] = "completed"
        raw["finished_at"] = time.time()
        _append_log(job_id, "Completed stub mesh (install video input for full Vision3D pipeline)")
        return

    try:
        from apps.edge_agent.app.services.vision_3d_pipeline import Vision3DPipeline

        _append_log(job_id, f"Vision3DPipeline.run video={video_path}")

        def _run() -> dict[str, Any]:
            pipeline = Vision3DPipeline()
            return pipeline.run(
                video_path=str(video_path),
                output_filename=f"job_{job_id}",
                max_frames=40,
                frame_step=5,
                enable_depth=True,
            )

        result = await asyncio.to_thread(_run)
        raw["result"] = result
        if result.get("status") == "success":
            mesh = result.get("mesh_path") or result.get("output_path")
            if mesh and Path(mesh).exists():
                raw["mesh_path"] = str(mesh)
            raw["status"] = "completed"
            _append_log(job_id, "Vision3D pipeline completed successfully")
        else:
            raw["status"] = "failed"
            raw["error"] = result.get("message", "pipeline error")
            _append_log(job_id, f"ERROR: {raw['error']}")
    except Exception as exc:
        raw["status"] = "failed"
        raw["error"] = str(exc)
        _append_log(job_id, f"ERROR: {exc}")
    finally:
        raw["finished_at"] = time.time()
        _append_log(job_id, f"Job finished with status={raw['status']}")


def schedule_job(job_id: str) -> None:
    asyncio.create_task(run_job_async(job_id))


def set_job_video_path(job_id: str, path: str) -> None:
    raw = _JOBS.get(job_id)
    if not raw:
        raise KeyError(job_id)
    raw["video_path"] = path
    raw["input_path"] = path
