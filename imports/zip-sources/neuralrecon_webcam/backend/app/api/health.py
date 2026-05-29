"""backend/app/api/health.py"""
from fastapi import APIRouter
from app.core.config import settings
import torch, cv2

router = APIRouter()

@router.get("")
def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "cuda_available": torch.cuda.is_available(),
        "opencv_version": cv2.__version__,
        "neuralrecon_root": str(settings.NEURALRECON_ROOT),
        "voxel_size": settings.VOXEL_SIZE,
        "n_views": settings.N_VIEWS,
    }
