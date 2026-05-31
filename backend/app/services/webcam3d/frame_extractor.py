from pathlib import Path

import cv2

from app.services.webcam3d.config import UPLOAD_DIR, FRAME_DIR
from app.services.webcam3d.file_utils import ensure_dir


def find_uploaded_video(video_id: str) -> Path:
    """Find uploaded video in uploads/{video_id}/."""
    video_dir = UPLOAD_DIR / video_id
    if not video_dir.exists():
        raise FileNotFoundError(f"Video folder not found: {video_id}")

    videos = list(video_dir.glob("input_video.*"))
    if not videos:
        raise FileNotFoundError(f"No uploaded video found for {video_id}")
    return videos[0]


def extract_frames(video_id: str, frame_interval: int, max_frames: int):
    """
    Extract frames from video using OpenCV.

    These frames become the input for:
    - feature matching
    - camera pose estimation
    - triangulation
    - point cloud creation
    - mesh reconstruction
    """
    video_path = find_uploaded_video(video_id)
    output_dir = FRAME_DIR / video_id
    ensure_dir(output_dir)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    saved_frames = []
    frame_index = 0
    saved_count = 0

    while True:
        success, frame = cap.read()
        if not success:
            break

        if frame_index % frame_interval == 0:
            frame_name = f"frame_{saved_count:06d}.jpg"
            frame_path = output_dir / frame_name
            cv2.imwrite(str(frame_path), frame)
            saved_frames.append(str(frame_path))
            saved_count += 1

            if saved_count >= max_frames:
                break

        frame_index += 1

    cap.release()

    return {
        "video_id": video_id,
        "frame_count": saved_count,
        "frames": saved_frames,
        "preview_frames": saved_frames[:5],
    }

# TODO:
# - Skip blurry frames using Laplacian variance.
# - Remove near-duplicate frames.
# - Select frames by optical-flow baseline.
