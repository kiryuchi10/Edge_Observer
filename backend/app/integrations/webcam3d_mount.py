"""
Mount Webcam3D routes on the unified backend (single process, port 8000).

Canonical implementation: backend/app/api/webcam3d + backend/app/services/webcam3d
"""

from __future__ import annotations

import logging

from fastapi import FastAPI

logger = logging.getLogger(__name__)


def register_webcam3d_routes(app: FastAPI) -> bool:
    try:
        from app.api.webcam3d.routes_face_mesh import router as face_mesh_router
        from app.api.webcam3d.routes_mesh import router as mesh_router
        from app.api.webcam3d.routes_modeling import router as modeling_router
        from app.api.webcam3d.routes_multi_camera import router as multi_camera_router
        from app.api.webcam3d.routes_process import router as process_router
        from app.api.webcam3d.routes_upload import router as upload_router
        from app.api.webcam3d.routes_websocket import router as websocket_router
    except Exception as exc:
        logger.warning("Webcam3D routes not mounted: %s", exc)
        return False

    app.include_router(upload_router, prefix="/api/upload", tags=["webcam3d"])
    app.include_router(process_router, prefix="/api/process", tags=["webcam3d"])
    app.include_router(mesh_router, prefix="/api/mesh", tags=["webcam3d"])
    app.include_router(modeling_router, prefix="/api/modeling", tags=["webcam3d"])
    app.include_router(face_mesh_router, prefix="/api/face-mesh", tags=["webcam3d"])
    app.include_router(multi_camera_router, prefix="/api/multi-camera", tags=["webcam3d"])
    app.include_router(websocket_router, tags=["webcam3d"])

    logger.info(
        "Webcam3D routes mounted on unified backend: /api/upload, /api/process, "
        "/api/face-mesh, /api/modeling, /api/ws/..."
    )
    return True
