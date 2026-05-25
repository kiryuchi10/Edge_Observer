from pathlib import Path

# Backend root directory: apps/backend
BASE_DIR = Path(__file__).resolve().parent.parent

# Uploaded raw video files are stored here.
UPLOAD_DIR = BASE_DIR / "uploads"

# Extracted image frames are stored here.
FRAME_DIR = BASE_DIR / "frames"

# Generated point cloud and mesh files are stored here.
MESH_DIR = BASE_DIR / "meshes"

# Accepted video extensions.
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm"}

# React dev server origin.
FRONTEND_ORIGIN = "http://localhost:5173"

# Ensure local storage folders exist.
for folder in [UPLOAD_DIR, FRAME_DIR, MESH_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

# TODO:
# - Move these settings into .env using pydantic-settings.
# - Add max upload size.
# - Add database URL when project history is needed.
