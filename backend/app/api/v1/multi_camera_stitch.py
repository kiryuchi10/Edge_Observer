"""Unified API: multi-camera real-config stitch → 3D (delegates to packages.multi_camera_stitch)."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

import cv2
import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from packages.multi_camera_stitch.pipeline import default_config_dir, load_pipeline_settings, run_panorama_pipeline

router = APIRouter(tags=["multi-camera-stitch"])
OUTPUT_ROOT = REPO / "data" / "multi_camera_runs"


class StitchSettings(BaseModel):
    config_dir: str | None = None
    auto_homography: bool = True
    feature_type: str = Field(default="sift")
    grid_step: int = 4
    depth_scale: float = 0.008
    voxel_size: float = 0.02
    export_format: str = "glb"
    blender_path: str | None = None


@router.get("/config")
async def get_config() -> dict:
    cfg = default_config_dir()
    return {"config_dir": str(cfg), "pipeline_settings": load_pipeline_settings(cfg)}


@router.post("/run")
async def run_stitch(
    files: list[UploadFile] = File(...),
    camera_names: str = Form(""),
    settings_json: str = Form("{}"),
) -> dict:
    if len(files) < 2:
        raise HTTPException(400, "Need at least 2 camera images")
    overrides = json.loads(settings_json) if settings_json.strip() else {}
    body = StitchSettings.model_validate(overrides)
    names = [n.strip() for n in camera_names.split(",") if n.strip()]
    imgs: dict[str, np.ndarray] = {}
    for i, uf in enumerate(files):
        buf = await uf.read()
        img = cv2.imdecode(np.frombuffer(buf, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(400, f"Bad image {uf.filename}")
        key = names[i] if i < len(names) else Path(uf.filename or f"cam{i}").stem
        imgs[key] = img

    run_id = str(uuid.uuid4())[:8]
    out = OUTPUT_ROOT / run_id
    result = run_panorama_pipeline(
        imgs,
        out,
        config_dir=Path(body.config_dir) if body.config_dir else None,
        settings_override={
            "use_mock_data": False,
            "stitch": {"auto_homography_if_missing": body.auto_homography, "feature_type": body.feature_type},
            "mesh_extraction": {
                "grid_step": body.grid_step,
                "depth_scale": body.depth_scale,
                "voxel_size": body.voxel_size,
            },
        },
    )
    result["run_id"] = run_id
    return result


@router.post("/demo")
async def demo_notice() -> dict:
    return {
        "status": "deprecated_mock",
        "message": "Synthetic demo disabled. Use POST /api/v1/multi-camera-stitch/run with real camera images.",
        "use_mock_data": False,
        "config": str(default_config_dir()),
    }
