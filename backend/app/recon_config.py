"""Settings for Webcam → 3D Reconstruction → Blender MCP pipeline."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO = Path(__file__).resolve().parents[2]


class ReconSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_REPO / ".env"), extra="ignore")

    device: str = Field(default="cpu", validation_alias="RECON_DEVICE")
    yolo_model: str = Field(default="yolov8n.pt", validation_alias="YOLO_MODEL")
    output_dir: Path = Field(default=_REPO / "data" / "recon")
    blender_host: str = Field(default="localhost", validation_alias="BLENDER_HOST")
    blender_port: int = Field(default=9876, validation_alias="BLENDER_PORT")
    siammask_weights: Path = Field(
        default=_REPO / "vendor" / "siammask" / "experiments" / "siammask_sharp" / "SiamMask_DAVIS.pth"
    )
    siammask_config: Path = Field(
        default=_REPO / "vendor" / "siammask" / "experiments" / "siammask_sharp" / "config_davis.json"
    )
    neuralrecon_ckpt: Path = Field(default=_REPO / "data" / "models" / "neuralrecon_scannet.ckpt")
    reconstruction_mode: str = Field(default="lite", validation_alias="RECONSTRUCTION_MODE")
    stream_fps: float = Field(default=30.0)
    fragment_size: int = Field(default=9)

    # Edge (RPi5 / ARM64) — see docs/recon3d/EDGE_SETUP.md
    edge_mode: bool = Field(default=False, validation_alias="RECON_EDGE_MODE")
    yolo_backend: str = Field(default="ultralytics", validation_alias="YOLO_BACKEND")
    ncnn_param: Path = Field(default=_REPO / "ml" / "models" / "yolov8n_ncnn_opt.param")
    ncnn_bin: Path = Field(default=_REPO / "ml" / "models" / "yolov8n_ncnn_opt.bin")
    ncnn_input_size: int = Field(default=320, validation_alias="NCNN_INPUT_SIZE")
    recon_backend: str = Field(default="lite", validation_alias="RECON_BACKEND")
    webcam_device: int = Field(default=0, validation_alias="WEBCAM_DEVICE")
    frame_width: int = Field(default=640, validation_alias="FRAME_WIDTH")
    frame_height: int = Field(default=480, validation_alias="FRAME_HEIGHT")
    target_fps: int = Field(default=10, validation_alias="TARGET_FPS")
    midas_model: str = Field(default="MiDaS_small", validation_alias="MIDAS_MODEL")
    voxel_size_cm: float = Field(default=1.5, validation_alias="VOXEL_SIZE_CM")


recon_settings = ReconSettings()
