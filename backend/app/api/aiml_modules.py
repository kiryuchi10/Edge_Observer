"""AIML module stubs (packages/neuralrecon_aiml) exposed on unified backend."""

from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

router = APIRouter(prefix="/api", tags=["aiml"])

REPO = Path(__file__).resolve().parents[3]
AIML_PKG = REPO / "packages" / "neuralrecon_aiml"
OUT = REPO / "backend" / "data" / "aiml_outputs"
OUT.mkdir(parents=True, exist_ok=True)

_JOBS: dict[str, dict[str, Any]] = {}


@router.get("/aiml/info")
async def aiml_info() -> dict[str, Any]:
    modules = []
    if AIML_PKG.exists():
        for rel in (
            "models/enhanced_neucon_network.py",
            "training/train_enhanced.py",
            "superres/superres_pipeline.py",
            "gen3d/gen3d_pipeline.py",
            "augmentation/augmentation_extended.py",
            "evaluation/evaluation_enhanced.py",
        ):
            p = AIML_PKG / rel
            modules.append({"path": str(p.relative_to(REPO)), "exists": p.exists()})
    return {
        "package": "packages/neuralrecon_aiml",
        "mode": "reference_stub",
        "note": "Full torch training requires GPU + NeuralRecon deps; stubs run on CPU via OpenCV.",
        "modules": modules,
    }


@router.post("/superres/upscale")
async def superres_upscale(file: UploadFile = File(...), scale: int = 4) -> dict[str, Any]:
    job_id = uuid.uuid4().hex[:10]
    job_dir = OUT / "superres" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    in_path = job_dir / (file.filename or "input.png")
    in_path.write_bytes(await file.read())

    out_path = job_dir / f"upscaled_{scale}x.png"
    try:
        import cv2
        import numpy as np

        img = cv2.imdecode(np.fromfile(str(in_path), dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Could not decode image")
        h, w = img.shape[:2]
        up = cv2.resize(img, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC)
        cv2.imwrite(str(out_path), up)
        mode = "opencv_bicubic_stub"
    except Exception as exc:
        raise HTTPException(500, f"Super-res failed: {exc}") from exc

    job = {
        "job_id": job_id,
        "status": "completed",
        "mode": mode,
        "scale": scale,
        "input_path": str(in_path),
        "output_path": str(out_path),
        "reference_module": "packages/neuralrecon_aiml/superres/superres_pipeline.py",
    }
    _JOBS[job_id] = job
    return job


@router.get("/superres/{job_id}")
async def superres_status(job_id: str) -> dict[str, Any]:
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.post("/gen3d/image-to-3d")
async def gen3d_image_to_3d(
    file: UploadFile = File(...),
    num_views: int = Form(6),
    decimate: int = Form(150_000),
) -> dict[str, Any]:
    job_id = uuid.uuid4().hex[:10]
    job_dir = OUT / "gen3d" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    in_path = job_dir / (file.filename or "input.png")
    in_path.write_bytes(await file.read())

    # Minimal placeholder mesh (stub)
    obj_path = job_dir / "output_stub.obj"
    obj_path.write_text(
        "# Gen3D stub mesh\n"
        "v 0 0 0\nv 0.5 0 0\nv 0 0.5 0\nv 0 0 0.5\n"
        "f 1 2 3\nf 1 3 4\nf 1 4 2\nf 2 3 4\n",
        encoding="utf-8",
    )
    job = {
        "job_id": job_id,
        "status": "completed",
        "mode": "stub",
        "num_views": num_views,
        "decimate": decimate,
        "input_path": str(in_path),
        "output_path": str(obj_path),
        "reference_module": "packages/neuralrecon_aiml/gen3d/gen3d_pipeline.py",
        "created_at": time.time(),
    }
    _JOBS[job_id] = job
    return job


@router.get("/gen3d/{job_id}")
async def gen3d_status(job_id: str) -> dict[str, Any]:
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job
