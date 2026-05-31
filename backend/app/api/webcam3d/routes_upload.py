from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

from app.services.webcam3d.config import UPLOAD_DIR, ALLOWED_VIDEO_EXTENSIONS
from app.services.webcam3d.file_utils import create_video_id, ensure_dir, get_file_extension

router = APIRouter()


@router.post("/video")
async def upload_video(file: UploadFile = File(...)):
    """
    Upload a video file.

    Purpose:
    - Receive mp4/webm/mov/avi from frontend.
    - Create UUID video_id.
    - Save into uploads/{video_id}/input_video.ext.
    - Return video_id for later frame extraction/reconstruction.
    """
    ext = get_file_extension(file.filename or "")

    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    video_id = create_video_id()
    save_dir = UPLOAD_DIR / video_id
    ensure_dir(save_dir)

    save_path = save_dir / f"input_video{ext}"
    content = await file.read()
    save_path.write_bytes(content)

    return {
        "video_id": video_id,
        "filename": file.filename,
        "saved_path": str(save_path),
    }


@router.get("/video/{video_id}/stream")
def stream_uploaded_video(video_id: str):
    """Serve uploaded source video for dashboard playback."""
    video_dir = UPLOAD_DIR / video_id
    if not video_dir.exists():
        raise HTTPException(status_code=404, detail="Video not found")
    for path in sorted(video_dir.glob("input_video.*")):
        media = "video/mp4" if path.suffix == ".mp4" else "video/webm"
        return FileResponse(path=str(path), media_type=media, filename=path.name)
    raise HTTPException(status_code=404, detail="Video file not found")


# TODO:
# - Add upload progress through WebSocket.
# - Validate corrupted video files.
# - Store upload metadata in DB.
