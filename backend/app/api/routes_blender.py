"""POST /api/blender/open — launch Blender GUI from the dashboard."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..services.blender_controller import BlenderController

router = APIRouter(prefix="/api/blender", tags=["blender"])


class OpenBlenderRequest(BaseModel):
    """Open Blender with an optional mesh file or project reference."""

    file_path: str | None = Field(default=None, description="Local .blend/.obj/.ply/.glb path")
    mesh_url: str | None = Field(default=None, description="API-relative mesh URL")
    project_id: str | None = None
    object_id: str | None = None
    video_id: str | None = None
    filename: str = "mesh.obj"


def _open_via_webcam3d_service(req: OpenBlenderRequest) -> dict | None:
    """Resolve mesh from webcam3d storage when ids/urls are provided."""
    if not any([req.mesh_url, req.project_id, req.object_id, req.video_id]):
        return None

    import sys
    from pathlib import Path

    w3d = Path(__file__).resolve().parents[3] / "apps" / "webcam3d-backend"
    w3d_str = str(w3d)
    inserted = w3d_str not in sys.path
    if inserted:
        sys.path.insert(0, w3d_str)
    try:
        from app.services.blender_service import open_mesh_in_blender_gui

        return open_mesh_in_blender_gui(
            mesh_url=req.mesh_url,
            project_id=req.project_id,
            object_id=req.object_id,
            video_id=req.video_id,
            filename=req.filename,
        )
    finally:
        if inserted:
            sys.path.remove(w3d_str)


@router.post("/open")
def open_blender(req: OpenBlenderRequest) -> dict:
    """
    React Open Blender button → this endpoint → subprocess → Blender GUI.

    Priority:
    1. mesh_url / project_id / object_id / video_id (webcam3d mesh store)
    2. file_path (local path, requires ALLOW_LOCAL_FILE_OPEN=true)
    3. BLENDER_DEFAULT_FILE or empty Blender
    """
    mesh_result = _open_via_webcam3d_service(req)
    if mesh_result is not None:
        return mesh_result

    controller = BlenderController()
    return controller.open_blender(req.file_path)


@router.get("/health")
def blender_health() -> dict:
    exe = BlenderController().blender_executable
    return {
        "status": "ok",
        "blender_configured": bool(exe),
        "blender_executable": exe,
    }
