"""backend/app/api/frames.py — Frame upload + quality endpoints"""
import time
from pathlib import Path
from fastapi import APIRouter, UploadFile, File
import cv2, numpy as np
from app.core.config import settings

router = APIRouter()
_frame_log = []   # simple in-memory ring buffer

@router.post("/upload")
async def upload_frame(file: UploadFile = File(...)):
    """Accept a JPEG frame from an edge device (e.g. Raspberry Pi)."""
    data = await file.read()
    arr  = np.frombuffer(data, np.uint8)
    img  = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {"error": "invalid image"}

    blur = float(cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
    ts = int(time.time() * 1000)
    path = Path(settings.FRAME_DIR) / f"frame_{ts}.jpg"
    cv2.imwrite(str(path), img)

    rec = {"filename": path.name, "blur_score": round(blur, 2), "ts": ts,
           "usable": blur > 80.0, "shape": list(img.shape[:2])}
    _frame_log.append(rec)
    if len(_frame_log) > 200:
        _frame_log.pop(0)
    return rec

@router.get("/recent")
def recent_frames(n: int = 20):
    return _frame_log[-n:]

@router.get("/count")
def frame_count():
    return {"count": len(list(Path(settings.FRAME_DIR).glob("*.jpg")))}
