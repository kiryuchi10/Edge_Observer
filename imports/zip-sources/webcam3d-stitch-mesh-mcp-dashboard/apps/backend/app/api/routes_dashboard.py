from fastapi import APIRouter
from app.config import ALLOWED_VIDEO_EXTENSIONS, ALLOWED_MODEL_EXTENSIONS

router = APIRouter()

@router.get("/dashboard-config")
def dashboard_config():
    """
    Frontend bootstrap configuration.

    목적:
    - 프론트엔드가 하드코딩 없이 지원 파일 형식, pipeline mode, MCP command 예시를 읽게 합니다.
    - 나중에 AI/ML 모델 설치 상태(YOLO, Mask R-CNN, COLMAP 등)를 여기에 노출할 수 있습니다.
    """
    return {
        "video_extensions": sorted(ALLOWED_VIDEO_EXTENSIONS),
        "mesh_extensions": sorted(ALLOWED_MODEL_EXTENSIONS),
        "pipeline_modes": ["sparse_sfm", "mcp_primitives", "mesh_upload"],
        "future_modes": ["colmap", "midas_depth", "zoedepth", "yolo_seg", "mask_rcnn", "aruco_scale"],
        "quick_commands": [
            "make circle radius 2",
            "make cube size 1.5",
            "make cylinder radius 1 height 3",
            "make sphere radius 1",
            "make ring radius 2 tube 0.15",
        ],
        "math_notes": {
            "projection": "s[u,v,1]^T = K[R|t][X,Y,Z,1]^T",
            "triangulation": "x1=P1X and x2=P2X",
            "circle": "x=r cos(theta), y=r sin(theta)",
            "sphere": "x=r sin(phi)cos(theta), y=r sin(phi)sin(theta), z=r cos(phi)",
        },
    }
