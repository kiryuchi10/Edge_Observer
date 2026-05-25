from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
FRAME_DIR = BASE_DIR / "frames"
MESH_DIR = BASE_DIR / "meshes"
MODEL_DIR = BASE_DIR / "models"
LOG_DIR = BASE_DIR / "logs"

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm"}
ALLOWED_MODEL_EXTENSIONS = {".obj", ".ply", ".stl"}
FRONTEND_ORIGIN = "http://localhost:5173"

for folder in [UPLOAD_DIR, FRAME_DIR, MESH_DIR, MODEL_DIR, LOG_DIR]:
    folder.mkdir(parents=True, exist_ok=True)
