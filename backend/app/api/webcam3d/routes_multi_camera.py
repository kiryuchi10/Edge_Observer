"""Multi-camera stitch (real config) → panorama mesh → Blender export."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services.webcam3d.config import MODEL_DIR
from app.services.webcam3d.blender_service import refine_mesh_file, resolve_blender_path

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from packages.multi_camera_stitch.pipeline import (  # noqa: E402
    default_config_dir,
    load_pipeline_settings,
    run_panorama_pipeline,
)

router = APIRouter()
OUTPUT_ROOT = MODEL_DIR / "multi_camera_runs"


class StitchSettingsBody(BaseModel):
    config_dir: str | None = None
    auto_homography: bool = True
    feature_type: str = "sift"
    panorama_size: list[int] | None = None
    grid_step: int = 4
    depth_scale: float = 0.008
    voxel_size: float = 0.02
    blender_export: bool = True
    export_format: str = "glb"
    blender_path: str | None = None


@router.get("/config")
def get_config_template() -> dict[str, Any]:
    """Return pipeline_settings + paths to homo/stitch JSON (real data, not mock)."""
    cfg_dir = default_config_dir()
    settings = load_pipeline_settings(cfg_dir)
    return {
        "config_dir": str(cfg_dir),
        "pipeline_settings": settings,
        "files": {
            "homo_params": str(cfg_dir / "homo_params.json"),
            "stitch_params": str(cfg_dir / "stitch_params.json"),
            "trans_params": str(cfg_dir / "trans_params.json"),
        },
        "note": "Upload one image per camera name matching stitch_params members (e.g. lamp01..lamp05)",
    }


@router.post("/run")
async def run_multi_camera_stitch(
    files: list[UploadFile] = File(..., description="Camera images; filename stem = camera id"),
    camera_names: str = Form("", description="Comma-separated names if filenames are generic"),
    settings_json: str = Form("{}", description="JSON StitchSettingsBody overrides"),
) -> dict[str, Any]:
    """
    Real-data pipeline:
    1) Stitch cameras using config/homo_params.json + stitch_params.json
    2) Extrude 2D panorama to height mesh
    3) Export OBJ + optional Blender GLB/FBX/OBJ
    """
    if len(files) < 2:
        raise HTTPException(400, "Upload at least 2 camera images")

    try:
        overrides = json.loads(settings_json) if settings_json.strip() else {}
    except json.JSONDecodeError as exc:
        raise HTTPException(400, f"Invalid settings_json: {exc}") from exc

    body = StitchSettingsBody.model_validate(overrides)
    names_override = [n.strip() for n in camera_names.split(",") if n.strip()]

    camera_images: dict[str, np.ndarray] = {}
    for i, uf in enumerate(files):
        data = await uf.read()
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(400, f"Invalid image: {uf.filename}")
        stem = Path(uf.filename or f"cam{i}").stem
        cam_id = names_override[i] if i < len(names_override) else stem
        camera_images[cam_id] = img

    run_id = str(uuid.uuid4())[:8]
    out_dir = OUTPUT_ROOT / run_id

    config_dir = Path(body.config_dir) if body.config_dir else default_config_dir()
    settings_override: dict[str, Any] = {
        "use_mock_data": False,
        "data_mode": "real",
        "stitch": {
            "auto_homography_if_missing": body.auto_homography,
            "feature_type": body.feature_type,
        },
        "mesh_extraction": {
            "grid_step": body.grid_step,
            "depth_scale": body.depth_scale,
            "voxel_size": body.voxel_size,
        },
        "blender_export": {"enabled": body.blender_export, "format": body.export_format},
    }
    if body.panorama_size:
        settings_override["stitch"]["panorama_size"] = body.panorama_size

    result = run_panorama_pipeline(
        camera_images,
        out_dir,
        config_dir=config_dir,
        settings_override=settings_override,
    )

    obj_path = Path(result["outputs"]["mesh_obj"])
    blender_result: dict[str, Any] = {"skipped": True}
    mesh_download = f"/api/multi-camera/files/{run_id}/panorama_mesh.obj"

    if body.blender_export and resolve_blender_path(body.blender_path):
        fmt = body.export_format.lower()
        export_path = out_dir / f"panorama_mesh.{fmt}"
        blender_result = refine_mesh_file(
            obj_path, export_path, export_format=fmt, blender_path=body.blender_path
        )
        if blender_result.get("status") == "ok":
            mesh_download = f"/api/multi-camera/files/{run_id}/panorama_mesh.{fmt}"

    result["run_id"] = run_id
    result["downloads"] = {
        "panorama_jpg": f"/api/multi-camera/files/{run_id}/stitched_panorama.jpg",
        "mesh_obj": f"/api/multi-camera/files/{run_id}/panorama_mesh.obj",
        "mesh_refined": mesh_download,
    }
    result["blender"] = blender_result
    return result


@router.get("/files/{run_id}/{filename}")
def download_run_file(run_id: str, filename: str):
    path = OUTPUT_ROOT / run_id / filename
    if not path.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(path=str(path), filename=filename)
