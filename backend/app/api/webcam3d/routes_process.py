import base64
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.services.webcam3d.config import FRAME_DIR
from app.schemas.webcam3d.process_schema import ExtractFramesRequest, ReconstructRequest
from app.services.webcam3d.face_mesh_fitting import stitch_views_multiplot
from app.services.webcam3d.frame_extractor import extract_frames
from app.services.webcam3d.reconstruction_service import reconstruct_sparse_pointcloud
from app.services.webcam3d.mesh_service import create_mesh_from_pointcloud
from app.api.webcam3d.routes_websocket import update_pipeline_progress

router = APIRouter()


async def _emit(video_id: str, stage: str, progress: int, message: str = "") -> None:
    try:
        await update_pipeline_progress(
            video_id,
            stage,
            progress,
            {"message": message},
        )
    except Exception:
        pass


@router.post("/extract-frames")
def extract_frames_endpoint(request: ExtractFramesRequest):
    """Extract frames from an uploaded video."""
    try:
        return extract_frames(request.video_id, request.frame_interval, request.max_frames)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reconstruct")
async def reconstruct_endpoint(request: ReconstructRequest):
    """Run sparse reconstruction and export mesh files."""
    video_id = request.video_id
    await _emit(video_id, "initialising", 0, "Starting reconstruction")
    try:
        await _emit(video_id, "feature_extraction", 15, "Matching frames (SIFT/ORB)")
        pcd, metrics = reconstruct_sparse_pointcloud(
            video_id=request.video_id,
            feature_type=request.feature_type,
            max_frames=request.max_frames,
            voxel_size=request.voxel_size,
        )
        await _emit(video_id, "mesh_generation", 70, "Poisson surface mesh")
        mesh_result = create_mesh_from_pointcloud(request.video_id, pcd, request.mesh_depth)
        await _emit(video_id, "complete", 100, "Reconstruction finished")

        return {
            "video_id": video_id,
            **metrics,
            "vertex_count": mesh_result["vertex_count"],
            "triangle_count": mesh_result["triangle_count"],
            "download_urls": {
                "pointcloud_ply": f"/api/mesh/{video_id}/pointcloud.ply",
                "mesh_obj": f"/api/mesh/{video_id}/mesh.obj",
                "mesh_ply": f"/api/mesh/{video_id}/mesh.ply",
                "mesh_stl": f"/api/mesh/{video_id}/mesh.stl",
            },
        }
    except Exception as e:
        await _emit(video_id, "error", 0, str(e))
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/pipeline-views/{video_id}")
def pipeline_views(video_id: str):
    """Multiplot (top / facade / bottom / sides) from extracted frames."""
    frame_dir = FRAME_DIR / video_id
    if not frame_dir.is_dir():
        raise HTTPException(
            status_code=404,
            detail="No frames found. Run Extract first.",
        )
    frames = sorted(frame_dir.glob("frame_*.jpg")) + sorted(frame_dir.glob("frame_*.png"))
    if not frames:
        raise HTTPException(status_code=404, detail="No frame images on disk.")
    mid = frames[len(frames) // 2]
    b64 = base64.b64encode(mid.read_bytes()).decode()
    result = stitch_views_multiplot(
        image_b64=f"data:image/jpeg;base64,{b64}",
        title=f"Pipeline views · {video_id[:8]}…",
    )
    result["source_frame"] = mid.name
    result["frame_count"] = len(frames)
    return result


# TODO:
# - Use BackgroundTasks/Celery for long reconstruction jobs.
# - Add progress/status endpoint.
# - Add typed error codes per failed stage.
