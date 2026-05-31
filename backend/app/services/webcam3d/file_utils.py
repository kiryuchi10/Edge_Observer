from pathlib import Path
from uuid import uuid4


def create_video_id() -> str:
    """Create a unique ID for each uploaded video/session."""
    return str(uuid4())


def ensure_dir(path: Path) -> None:
    """Create a directory if it does not already exist."""
    path.mkdir(parents=True, exist_ok=True)


def get_file_extension(filename: str) -> str:
    """Extract lowercase file extension from filename."""
    return Path(filename).suffix.lower()

# TODO:
# - Sanitize uploaded filenames.
# - Add cleanup function for old uploads/frames/meshes.
# - Add ZIP export helper.
