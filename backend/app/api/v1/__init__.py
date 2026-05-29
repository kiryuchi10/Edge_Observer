from fastapi import APIRouter

from .cad import router as cad_router
from .calibrations import router as calibrations_router
from .commands import router as commands_router
from .demo import router as demo_router
from .devices import router as devices_router
from .gtm import router as gtm_router
from .health import router as health_router
from .mcp_bridge import router as mcp_router
from .mesh_stitch import router as mesh_stitch_router
from .multi_camera_stitch import router as multi_camera_stitch_router
from .measurements import router as measurements_router
from .spec_documents import router as spec_documents_router
from .telemetry import router as telemetry_router
from .validation import router as validation_router
from .video_stitch import router as video_stitch_router
from .vision3d import router as vision3d_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health_router, tags=["health"])
api_router.include_router(gtm_router, prefix="/gtm", tags=["gtm"])
api_router.include_router(mcp_router, prefix="/mcp", tags=["mcp"])
api_router.include_router(mesh_stitch_router, prefix="/mesh-stitch", tags=["mesh-stitch"])
api_router.include_router(multi_camera_stitch_router, prefix="/multi-camera-stitch", tags=["multi-camera-stitch"])
api_router.include_router(demo_router, prefix="/demo", tags=["demo"])
api_router.include_router(devices_router, prefix="/devices", tags=["devices"])
api_router.include_router(telemetry_router, prefix="/telemetry", tags=["telemetry"])
api_router.include_router(commands_router, prefix="/commands", tags=["commands"])
api_router.include_router(measurements_router, prefix="/measurements", tags=["measurements"])
api_router.include_router(calibrations_router, prefix="/calibrations", tags=["calibrations"])
api_router.include_router(cad_router, prefix="/cad", tags=["cad"])
api_router.include_router(validation_router, prefix="/validation", tags=["validation"])
api_router.include_router(spec_documents_router, prefix="/spec-documents", tags=["spec-documents"])
api_router.include_router(video_stitch_router, prefix="/video-stitch", tags=["video-stitch"])
api_router.include_router(vision3d_router, prefix="/vision3d", tags=["vision3d"])

__all__ = ["api_router"]