from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
FRAME_DIR = BASE_DIR / "frames"
MESH_DIR = BASE_DIR / "meshes"
MODEL_DIR = BASE_DIR / "models"
FACE_MESH_TRAINING_DIR = BASE_DIR / "face_mesh_training"
LOG_DIR = BASE_DIR / "logs"

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm"}
ALLOWED_MODEL_EXTENSIONS = {".obj", ".ply", ".stl"}
FRONTEND_ORIGIN = "http://localhost:5173"

# Blender headless (Windows Start Menu shortcut target)
BLENDER_EXECUTABLE_PATH = os.environ.get(
    "BLENDER_EXECUTABLE_PATH",
    os.environ.get(
        "BLENDER_EXECUTABLE",
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender-launcher.exe",
    ),
)

for folder in [UPLOAD_DIR, FRAME_DIR, MESH_DIR, MODEL_DIR, FACE_MESH_TRAINING_DIR, LOG_DIR]:
    folder.mkdir(parents=True, exist_ok=True)
