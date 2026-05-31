from zipfile import ZipFile

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.services.webcam3d.config import MESH_DIR

router = APIRouter()


@router.get("/{video_id}/{filename}")
def download_mesh_file(video_id: str, filename: str):
    """
    생성된 mesh/pointcloud 파일 다운로드.

    목적:
    - Blender용 OBJ/PLY
    - SolidWorks/3D print workflow용 STL
    - 분석용 pointcloud.ply

    TODO:
    - 사용자 인증 추가
    - 파일 접근 권한 검증
    - 대용량 파일 streaming 최적화
    """
    file_path = MESH_DIR / video_id / filename

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Mesh file not found")

    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/octet-stream",
    )


@router.get("/{video_id}/download/all.zip")
def download_all_mesh_files(video_id: str):
    """
    생성된 결과물을 하나의 ZIP으로 묶어 다운로드.

    포함 대상:
    - pointcloud.ply
    - mesh.obj
    - mesh.ply
    - mesh.stl

    목적:
    프론트엔드에서 사용자가 결과 파일을 한 번에 받아 Blender/Rhino/FreeCAD/SolidWorks
    reverse engineering workflow로 넘길 수 있게 함.
    """
    mesh_dir = MESH_DIR / video_id

    if not mesh_dir.exists():
        raise HTTPException(status_code=404, detail="Mesh folder not found")

    zip_path = mesh_dir / "mesh_outputs.zip"
    expected_files = ["pointcloud.ply", "mesh.obj", "mesh.ply", "mesh.stl"]

    with ZipFile(zip_path, "w") as zipf:
        for name in expected_files:
            file_path = mesh_dir / name
            if file_path.exists():
                zipf.write(file_path, arcname=name)

    return FileResponse(
        path=str(zip_path),
        filename="mesh_outputs.zip",
        media_type="application/zip",
    )
