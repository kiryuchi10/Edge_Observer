from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import FRONTEND_ORIGIN
from app.api.routes_upload import router as upload_router
from app.api.routes_process import router as process_router
from app.api.routes_mesh import router as mesh_router

app = FastAPI(
    title="Webcam 3D Stitch Mesh API",
    description="Video/webcam frames to point cloud and mesh reconstruction backend",
    version="0.1.0",
)

# Allows React frontend to call FastAPI during local development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router, prefix="/api/upload", tags=["Upload"])
app.include_router(process_router, prefix="/api/process", tags=["Process"])
app.include_router(mesh_router, prefix="/api/mesh", tags=["Mesh"])


@app.get("/api/health")
def health_check():
    """Backend health check for frontend online/offline status."""
    return {"status": "ok", "message": "Backend is running"}

# TODO:
# - Add global exception handler.
# - Add request logging middleware.
# - Add WebSocket endpoint for progress updates.
