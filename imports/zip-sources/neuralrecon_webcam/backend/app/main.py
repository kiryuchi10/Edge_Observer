"""
backend/app/main.py
NeuralRecon Webcam → 3D Reconstruction  —  FastAPI backend

Full pipeline:
  Webcam frames  →  Frame buffer (Redis/disk)
  →  MnasMulti FPN features
  →  Back-project to 3D voxel volume
  →  SPVCNN sparse 3-D backbone
  →  ConvGRU incremental fusion
  →  TSDF volume  →  Marching cubes  →  .ply mesh
  →  WebSocket live log stream
  →  REST API for dashboard consumption
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.core.config import settings
from app.api import frames, reconstruction, stream, health, metrics

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="NeuralRecon 3D Dashboard API",
    version="1.0.0",
    description="Real-time monocular 3D reconstruction from webcam via NeuralRecon",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOW_ORIGINS_LIST,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated meshes and renders as static files.
Path(settings.MESH_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/static/meshes", StaticFiles(directory=settings.MESH_DIR), name="meshes")

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(health.router,         prefix="/api/health",          tags=["health"])
app.include_router(frames.router,         prefix="/api/frames",          tags=["frames"])
app.include_router(reconstruction.router, prefix="/api/reconstruction",  tags=["reconstruction"])
app.include_router(metrics.router,        prefix="/api/metrics",         tags=["metrics"])
app.include_router(stream.router,         prefix="/api/stream",          tags=["stream"])
