from fastapi import APIRouter, HTTPException

from app.schemas.process_schema import ExtractFramesRequest, ReconstructRequest
from app.services.frame_extractor import extract_frames
from app.services.reconstruction_service import reconstruct_sparse_pointcloud
from app.services.mesh_service import create_mesh_from_pointcloud

router = APIRouter()


@router.post("/extract-frames")
def extract_frames_endpoint(request: ExtractFramesRequest):
    """Extract frames from an uploaded video."""
    try:
        return extract_frames(request.video_id, request.frame_interval, request.max_frames)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reconstruct")
def reconstruct_endpoint(request: ReconstructRequest):
    """Run sparse reconstruction and export mesh files."""
    try:
        pcd, metrics = reconstruct_sparse_pointcloud(
            video_id=request.video_id,
            feature_type=request.feature_type,
            max_frames=request.max_frames,
            voxel_size=request.voxel_size,
        )
        mesh_result = create_mesh_from_pointcloud(request.video_id, pcd, request.mesh_depth)
        video_id = request.video_id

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
        raise HTTPException(status_code=500, detail=str(e))

# TODO:
# - Use BackgroundTasks/Celery for long reconstruction jobs.
# - Add progress/status endpoint.
# - Add typed error codes per failed stage.
