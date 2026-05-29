"""
backend/app/core/config.py
All environment-variable-backed settings for the backend.
"""
import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "NeuralRecon Webcam 3D"

    # ── Paths ─────────────────────────────────────────────────────────────────
    DATA_ROOT:           Path = Path("./data")
    FRAME_DIR:           Path = Path("./data/frames")
    MESH_DIR:            Path = Path("./data/meshes")
    LOG_DIR:             Path = Path("./data/logs")
    CHECKPOINT_PATH:     str  = "./checkpoints/release/checkpoint.ckpt"
    NEURALRECON_ROOT:    Path = Path("../NeuralRecon-master")
    NEURALRECON_CONFIG:  str  = "config/demo.yaml"

    # ── Model ─────────────────────────────────────────────────────────────────
    VOXEL_SIZE:          float = 0.04          # metres per voxel
    N_VOX:               List[int] = [128, 224, 192]
    N_LAYER:             int   = 3
    N_VIEWS:             int   = 9             # frames per fragment
    FRAGMENT_OVERLAP:    int   = 3             # overlapping frames between fragments
    IMG_W:               int   = 640
    IMG_H:               int   = 480
    # Camera intrinsics (ARKit / RealSense defaults — override per device)
    FX: float = 577.87061
    FY: float = 577.87061
    CX: float = 319.87654
    CY: float = 239.87654

    # ── Runtime ───────────────────────────────────────────────────────────────
    PYTHON_BIN:          str  = "python"
    MAX_LOG_LINES:       int  = 500
    ALLOW_ORIGINS:       str  = "http://localhost:5173,http://127.0.0.1:5173"

    # ── Feature flags ─────────────────────────────────────────────────────────
    USE_GPU:             bool = True
    ENABLE_SUPERRES:     bool = False          # Real-ESRGAN 4× before reconstruction
    ENABLE_POSE_ESTIMATION: bool = True        # ORB-SLAM3 / COLMAP fallback

    @property
    def ALLOW_ORIGINS_LIST(self) -> List[str]:
        return [o.strip() for o in self.ALLOW_ORIGINS.split(",") if o.strip()]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Ensure all data directories exist on import.
for d in [settings.DATA_ROOT, settings.FRAME_DIR, settings.MESH_DIR, settings.LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)
