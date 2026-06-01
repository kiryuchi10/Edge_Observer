"""GET /api/export/{id} — download GLB / OBJ."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..recon_config import recon_settings

router = APIRouter()


@router.get("/export/{mesh_id}")
async def export_mesh(mesh_id: str, format: str = "glb"):
    base = recon_settings.output_dir
    if format == "glb":
        path = base / f"recon_{mesh_id}.glb"
    else:
        path = base / f"recon_{mesh_id}.{format}"
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"Mesh {mesh_id} not found")
    media = "model/gltf-binary" if format == "glb" else "application/octet-stream"
    return FileResponse(str(path), filename=path.name, media_type=media)
