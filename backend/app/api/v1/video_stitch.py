"""video_stitch API router."""
from __future__ import annotations
import asyncio
import os
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

router = APIRouter(prefix="/api/v1/video-stitch", tags=["video-stitch"])

# Try to import the service
try:
    from apps.edge_agent.app.services.video_stitch_3d import (
        BlenderSolidWorksExporter,
        FramePreprocessor,
        MeshReconstructor,
        ObjectSegmentor,
        PointCloudExtractor,
        SequentialFusion,
        VideoStitcher,
        library_info,
        process_video_to_3d,
    )
    SERVICE_AVAILABLE = True
except Exception:
    SERVICE_AVAILABLE = False


OUTPUT_DIR = Path("backend/data/models_3d")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/info")
async def get_info():
    """Library info endpoint."""
    if not SERVICE_AVAILABLE:
        return JSONResponse({
            "status": "unavailable",
            "message": "video_stitch_3d service not available",
        })
    info = library_info()
    info["service_available"] = True
    return info


@router.post("/demo")
async def demo_stitch():
    """Generate synthetic demo views for testing."""
    if not SERVICE_AVAILABLE:
        raise HTTPException(503, "Service unavailable")
    import numpy as np
    views = []
    for i in range(3):
        h, w = 240, 320
        img = np.zeros((h, w, 3), dtype=np.uint8)
        img[:, :, 0] = (i * 80) % 256
        img[80:160, 100:220] = (255, 255, 255)
        views.append(img)
    stitcher = VideoStitcher()
    try:
        result = stitcher.multi_stitch(views)
        return {
            "status": "success",
            "views": len(views),
            "stitched_shape": result.shape,
        }
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/process")
async def process_video(
    file: UploadFile = File(...),
    blender_path: str | None = None,
    output_filename: str | None = None,
    max_frames: int = 30,
):
    """Process uploaded video file through 3D reconstruction pipeline."""
    if not SERVICE_AVAILABLE:
        raise HTTPException(503, "Service unavailable")
    if not file.filename:
        raise HTTPException(400, "No file provided")
    if output_filename is None:
        output_filename = "video_3d_model"
    # Save uploaded file
    suffix = Path(file.filename).suffix.lower()
    video_path = OUTPUT_DIR / ("%s%s" % (uuid.uuid4().hex, suffix))
    try:
        content = await file.read()
        with open(video_path, "wb") as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(500, "Failed to save uploaded file: " + str(e))
    # Process
    try:
        result = process_video_to_3d(
            str(video_path),
            blender_path=blender_path,
            output_filename=output_filename,
            max_frames=max_frames,
        )
        return JSONResponse(result)
    except Exception as e:
        raise HTTPException(500, "Processing failed: " + str(e))
    finally:
        if video_path.exists():
            video_path.unlink()


@router.post("/segment")
async def segment_frame(file: UploadFile = File(...)):
    """Segment objects in a single frame image."""
    if not SERVICE_AVAILABLE:
        raise HTTPException(503, "Service unavailable")
    try:
        content = await file.read()
        import numpy as np
        import cv2
        nparr = np.frombuffer(content, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            raise HTTPException(400, "Invalid image")
        segmentor = ObjectSegmentor()
        masks = segmentor.segment_objects(image)
        colored = segmentor.assign_colors(masks, image)
        ok, buf = cv2.imencode(".png", colored)
        if not ok:
            raise HTTPException(500, "Failed to encode image")
        from fastapi.responses import Response
        return Response(content=buf.tobytes(), media_type="image/png")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/export/{filename}")
async def export_model(filename: str):
    """Download exported model file (obj, stl, ply)."""
    safe_name = os.path.basename(filename)
    file_path = OUTPUT_DIR / safe_name
    if not file_path.exists():
        raise HTTPException(404, "File not found")
    suffix = file_path.suffix.lower()
    media_types = {
        ".obj": "model/obj",
        ".stl": "model/stl",
        ".ply": "model/ply",
        ".glb": "model/gltf-binary",
    }
    return FileResponse(
        path=str(file_path),
        filename=safe_name,
        media_type=media_types.get(suffix, "application/octet-stream"),
    )


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service_available": SERVICE_AVAILABLE,
        "output_dir": str(OUTPUT_DIR),
    }
