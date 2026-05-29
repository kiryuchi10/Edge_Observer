from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import FRONTEND_ORIGIN
from app.api.routes_upload import router as upload_router
from app.api.routes_process import router as process_router
from app.api.routes_mesh import router as mesh_router
from app.api.routes_modeling import router as modeling_router
from app.api.routes_websocket import router as websocket_router
from app.api.routes_face_mesh import router as face_mesh_router
from app.api.routes_multi_camera import router as multi_camera_router

app = FastAPI(
    title="Webcam3D Stitch Mesh + MCP Modeling API",
    description="Video/Webcam reconstruction plus command-based 3D primitive modeling backend",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_ORIGIN,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5180",
        "http://localhost:5180",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router, prefix="/api/upload", tags=["Upload"])
app.include_router(process_router, prefix="/api/process", tags=["Process"])
app.include_router(mesh_router, prefix="/api/mesh", tags=["Mesh"])
app.include_router(modeling_router, prefix="/api/modeling", tags=["Modeling"])
app.include_router(face_mesh_router, prefix="/api/face-mesh", tags=["FaceMesh"])
app.include_router(multi_camera_router, prefix="/api/multi-camera", tags=["MultiCamera"])
app.include_router(websocket_router, tags=["WebSocket"])

@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "message": "Backend is running",
        "features": [
            "upload",
            "reconstruct",
            "modeling-command",
            "multi-camera-stitch-real-config",
            "mcp-ready",
        ],
    }
