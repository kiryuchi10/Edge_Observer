"""Demo JSON for webcam + Three.js skeleton viewer (no ML; stub geometry)."""

from pydantic import BaseModel, Field

from fastapi import APIRouter

router = APIRouter()


class Joint3D(BaseModel):
    id: str
    x: float
    y: float
    z: float


class SkeletonFrameResponse(BaseModel):
    """Wireframe box + optional joints; consumed by frontend/skeleton-viewer."""

    bbox_size: tuple[float, float, float] = Field(
        ...,
        description="Observed ROI half-extents-ish scale for visualization (meters arbitrary).",
    )
    bbox_center: tuple[float, float, float] = (0.0, 0.0, 0.0)
    joints: list[Joint3D] = Field(default_factory=list)
    observed_label: str = "observer_stub"
    cad_source: str | None = Field(
        default=None,
        description="Upstream CAD hint: blender|solidworks|nurbs_unknown",
    )


@router.get("/skeleton-demo", response_model=SkeletonFrameResponse)
async def skeleton_demo() -> SkeletonFrameResponse:
    return SkeletonFrameResponse(
        bbox_size=(0.35, 0.5, 0.12),
        bbox_center=(0.0, 0.08, -0.4),
        joints=[
            Joint3D(id="root", x=0.0, y=0.0, z=-0.4),
            Joint3D(id="top_left", x=-0.12, y=0.25, z=-0.38),
            Joint3D(id="top_right", x=0.12, y=0.25, z=-0.38),
            Joint3D(id="bottom_center", x=0.0, y=-0.15, z=-0.42),
        ],
        observed_label="webcam_roi_stub",
        cad_source="nurbs_outline_stub",
    )
