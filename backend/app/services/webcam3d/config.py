from pathlib import Path
import os


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


# Canonical data root (slim layout). Legacy uploads under apps/webcam3d-backend still work.
BASE_DIR = _repo_root() / "data" / "webcam3d"
_legacy = _repo_root() / "apps" / "webcam3d-backend"
if _legacy.is_dir() and any((_legacy / d).exists() for d in ("uploads", "meshes", "frames")):
    BASE_DIR = _legacy

UPLOAD_DIR = BASE_DIR / "uploads"
FRAME_DIR = BASE_DIR / "frames"
MESH_DIR = BASE_DIR / "meshes"
MODEL_DIR = BASE_DIR / "models"
FACE_MESH_TRAINING_DIR = BASE_DIR / "face_mesh_training"
LOG_DIR = BASE_DIR / "logs"

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm"}
ALLOWED_MODEL_EXTENSIONS = {".obj", ".ply", ".stl"}
FRONTEND_ORIGIN = "http://localhost:5173"

BLENDER_EXECUTABLE_PATH = os.environ.get(
    "BLENDER_EXECUTABLE_PATH",
    os.environ.get(
        "BLENDER_EXECUTABLE",
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender-launcher.exe",
    ),
)

for folder in [UPLOAD_DIR, FRAME_DIR, MESH_DIR, MODEL_DIR, FACE_MESH_TRAINING_DIR, LOG_DIR]:
    folder.mkdir(parents=True, exist_ok=True)
