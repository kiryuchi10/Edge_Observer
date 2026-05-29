"""Mesh stitching demo API under /api/v1/mesh-stitch."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from apps.edge_agent.app.services.mesh_stitch import (
    MeshPipeline,
    library_info,
    process_views,
    generate_demo_views,
)

router = APIRouter(tags=["mesh-stitch"])


class ViewCloudInput(BaseModel):
    view_id: str = Field(default="view_0")
    vertices: list[list[float]] = Field(default_factory=list)
    color: list[int] | None = None


class StitchRequest(BaseModel):
    views: list[ViewCloudInput] = Field(..., min_length=2)
    output_filename: str = Field(default="stitched_mesh")
    export_format: str = Field(default="glb")
    blender_path: str | None = None


class ProcessRequest(BaseModel):
    views: list[ViewCloudInput]
    blender_path: str | None = None
    voxel_size: float = 0.01
    merge_distance: float = 0.01
    output_filename: str = "stitched_mesh"
    export_format: str = "glb"


@router.get("/info")
async def mesh_info() -> dict:
    return library_info()


@router.post("/stitch")
async def stitch(request: StitchRequest) -> dict:
    view_clouds = [v.model_dump() for v in request.views]
    pipeline = MeshPipeline(blender_path=request.blender_path)
    result = pipeline.process(view_clouds, request.output_filename, request.export_format)

    return {
        "status": "success",
        "total_vertices": result.total_vertices,
        "total_faces": result.total_faces,
        "processing_time_ms": round(result.processing_time_ms, 2),
        "output_path": result.output_path,
        "alignments": [
            {
                "view_id": view_clouds[i].get("view_id", f"view_{i}") if i < len(view_clouds) else f"view_{i}",
                "fitness": a.fitness,
            }
            for i, a in enumerate(result.alignments)
        ],
    }


@router.post("/process")
async def process(request: ProcessRequest) -> dict:
    view_clouds = [v.model_dump() for v in request.views]
    return process_views(
        view_clouds,
        blender_path=request.blender_path,
        voxel_size=request.voxel_size,
        merge_distance=request.merge_distance,
    )


@router.post("/demo")
async def demo(n_views: int = 3, points_per_view: int = 500) -> dict:
    """Synthetic point clouds only — prefer POST /api/v1/multi-camera-stitch/run for real images."""
    views = generate_demo_views(n=n_views, points_per_view=points_per_view)
    return {
        "status": "success",
        "data_mode": "mock_synthetic",
        "n_views": len(views),
        "views": views,
        "prefer_real_pipeline": "/api/v1/multi-camera-stitch/run",
        "note": "Mock demo for ICP/mesh stitch testing. Multi-camera 2D stitch uses real config at multi-camera-stitch/run.",
    }