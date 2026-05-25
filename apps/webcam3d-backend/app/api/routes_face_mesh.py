from fastapi import APIRouter, HTTPException

from app.schemas.face_mesh_schema import BuildFaceMeshRequest, RefineBlenderRequest
from app.services.face_mesh_service import build_face_mesh_from_selection
from app.services.blender_service import refine_project_mesh

router = APIRouter()


@router.post("/build-from-selection")
def build_from_selection(req: BuildFaceMeshRequest):
    """Extrude selected 2D face polygons into a combined 3D mesh (OBJ/PLY/STL)."""
    try:
        return build_face_mesh_from_selection(
            landmarks=[p.model_dump() for p in req.landmarks],
            polygons=[p.model_dump() for p in req.polygons],
            selected_polygon_ids=req.selected_polygon_ids,
            project_id=req.project_id,
            save_training_sample_flag=req.save_training_sample,
            video_id=req.video_id,
            refine_in_blender=req.refine_in_blender,
            export_format=req.export_format,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/refine-blender")
def refine_blender(req: RefineBlenderRequest):
    """Refine an existing OBJ with Blender headless (smooth + decimate + export)."""
    try:
        return refine_project_mesh(
            req.project_id,
            req.object_id,
            export_format=req.export_format,
            blender_path=req.blender_path,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
