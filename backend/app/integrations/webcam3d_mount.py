"""
Mount Webcam3D routes on the unified backend (single process, port 8000).

Implementation lives under apps/webcam3d-backend/; routes are registered here so
you do not need a separate server on :8010.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from fastapi import FastAPI

logger = logging.getLogger(__name__)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _webcam3d_root() -> Path:
    return _repo_root() / "apps" / "webcam3d-backend"


def _import_webcam3d_routers():
    """Import webcam3d `app.*` routers without colliding with backend `app` package."""
    w3d_root = str(_webcam3d_root())
    backend_root = str(_repo_root() / "backend")

    saved_modules = {
        k: v for k, v in sys.modules.items() if k == "app" or k.startswith("app.")
    }
    saved_path = sys.path.copy()

    try:
        for k in list(sys.modules):
            if k == "app" or k.startswith("app."):
                del sys.modules[k]

        sys.path = [w3d_root, str(_repo_root())] + [
            p for p in saved_path if p not in (w3d_root, backend_root)
        ]

        from app.api.routes_face_mesh import router as face_mesh_router
        from app.api.routes_mesh import router as mesh_router
        from app.api.routes_modeling import router as modeling_router
        from app.api.routes_multi_camera import router as multi_camera_router
        from app.api.routes_process import router as process_router
        from app.api.routes_upload import router as upload_router
        from app.api.routes_websocket import router as websocket_router

        return {
            "upload": upload_router,
            "process": process_router,
            "mesh": mesh_router,
            "modeling": modeling_router,
            "face_mesh": face_mesh_router,
            "multi_camera": multi_camera_router,
            "websocket": websocket_router,
        }
    finally:
        for k in list(sys.modules):
            if k == "app" or k.startswith("app."):
                del sys.modules[k]
        for k, v in saved_modules.items():
            sys.modules[k] = v
        sys.path[:] = saved_path


def register_webcam3d_routes(app: FastAPI) -> bool:
    try:
        routers = _import_webcam3d_routers()
    except Exception as exc:
        logger.warning("Webcam3D routes not mounted: %s", exc)
        return False

    app.include_router(routers["upload"], prefix="/api/upload", tags=["webcam3d"])
    app.include_router(routers["process"], prefix="/api/process", tags=["webcam3d"])
    app.include_router(routers["mesh"], prefix="/api/mesh", tags=["webcam3d"])
    app.include_router(routers["modeling"], prefix="/api/modeling", tags=["webcam3d"])
    app.include_router(routers["face_mesh"], prefix="/api/face-mesh", tags=["webcam3d"])
    app.include_router(routers["multi_camera"], prefix="/api/multi-camera", tags=["webcam3d"])
    app.include_router(routers["websocket"], tags=["webcam3d"])

    logger.info(
        "Webcam3D routes mounted on unified backend: /api/upload, /api/process, "
        "/api/face-mesh, /api/modeling, /api/ws/..."
    )
    return True
