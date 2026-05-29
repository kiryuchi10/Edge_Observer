"""backend/app/api/metrics.py — Pipeline quality metrics"""
from fastapi import APIRouter
from pathlib import Path
from app.core.config import settings

router = APIRouter()

@router.get("/meshes")
def list_meshes():
    """List all generated .ply meshes with file size."""
    meshes = []
    for p in sorted(Path(settings.MESH_DIR).glob("*.ply"), key=lambda x: x.stat().st_mtime, reverse=True):
        stat = p.stat()
        meshes.append({
            "filename": p.name,
            "url": f"/static/meshes/{p.name}",
            "size_kb": round(stat.st_size / 1024, 1),
            "mtime": stat.st_mtime,
        })
    return meshes

@router.get("/pipeline")
def pipeline_stats():
    """Return static pipeline stage info for the architecture diagram."""
    return {
        "stages": [
            {"id": 0, "name": "Webcam Capture",     "layer": "edge",    "tech": "OpenCV VideoCapture"},
            {"id": 1, "name": "Blur Filter",         "layer": "edge",    "tech": "Laplacian variance"},
            {"id": 2, "name": "Pose Estimation",     "layer": "edge",    "tech": "ORB + Essential Matrix"},
            {"id": 3, "name": "Fragment Buffer",     "layer": "buffer",  "tech": f"N={settings.N_VIEWS} frames, overlap={settings.FRAGMENT_OVERLAP}"},
            {"id": 4, "name": "MnasMulti FPN",       "layer": "model",   "tech": "MobileNet-α FPN, 3-scale features"},
            {"id": 5, "name": "Back-projection",     "layer": "model",   "tech": "ops/back_project.py, grid_sample"},
            {"id": 6, "name": "SPVCNN 3D backbone",  "layer": "model",   "tech": "torchsparse, 3 U-Net stages"},
            {"id": 7, "name": "ConvGRU Fusion",      "layer": "model",   "tech": "Incremental hidden state update"},
            {"id": 8, "name": "TSDF Volume",         "layer": "output",  "tech": f"voxel_size={settings.VOXEL_SIZE}m, {settings.N_VOX}"},
            {"id": 9, "name": "Marching Cubes",      "layer": "output",  "tech": "skimage.measure.marching_cubes"},
            {"id":10, "name": ".ply Mesh",           "layer": "output",  "tech": "trimesh export"},
        ]
    }
