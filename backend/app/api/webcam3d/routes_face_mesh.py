from fastapi import APIRouter, HTTPException

from app.schemas.webcam3d.face_mesh_schema import (
    BuildFaceMeshRequest,
    DetectRoiRequest,
    FitLandmarksRequest,
    OpenBlenderRequest,
    RefineBlenderRequest,
    StitchMultiplotRequest,
)
from app.services.webcam3d.face_mesh_service import build_face_mesh_from_selection
from app.services.webcam3d.blender_service import open_mesh_in_blender_gui, refine_project_mesh
from app.services.webcam3d.face_mesh_fitting import (
    detect_face_roi,
    fit_landmarks_from_anchors,
    stitch_views_multiplot,
)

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


@router.post("/fit-landmarks")
def fit_landmarks(req: FitLandmarksRequest):
    """Align mesh to user-clicked eyes / nose / mouth."""
    try:
        anchors = {k: v.model_dump() for k, v in req.anchors.items()}
        lm = [p.model_dump() for p in req.landmarks]
        return fit_landmarks_from_anchors(lm, anchors)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/detect-roi")
def detect_roi(req: DetectRoiRequest):
    """Face bbox + segmentation mask for ROI zoom."""
    try:
        lm = [p.model_dump() for p in req.landmarks] if req.landmarks else None
        return detect_face_roi(req.image_b64, lm)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stitch-views-multiplot")
def stitch_multiplot(req: StitchMultiplotRequest):
    """Python multiplot of stitch regions (top / facade / bottom / sides)."""
    try:
        return stitch_views_multiplot(req.image_b64, req.title)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/open-in-blender")
def open_in_blender(req: OpenBlenderRequest):
    """One-click: open the generated GLB/OBJ in Blender GUI."""
    try:
        return open_mesh_in_blender_gui(
            mesh_url=req.mesh_url,
            project_id=req.project_id,
            object_id=req.object_id,
            video_id=req.video_id,
            filename=req.filename,
            blender_path=req.blender_path,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/build-and-open-blender")
def build_and_open_blender(req: BuildFaceMeshRequest):
    """Build face mesh, optional Blender refine, then open Blender GUI."""
    try:
        result = build_face_mesh_from_selection(
            landmarks=[p.model_dump() for p in req.landmarks],
            polygons=[p.model_dump() for p in req.polygons],
            selected_polygon_ids=req.selected_polygon_ids,
            project_id=req.project_id,
            save_training_sample_flag=req.save_training_sample,
            video_id=req.video_id,
            refine_in_blender=req.refine_in_blender,
            export_format=req.export_format,
        )
        oid = result["object_id"]
        pid = result["project_id"]
        glb = result.get("files", {}).get("glb") or result.get("files", {}).get("obj")
        opened = open_mesh_in_blender_gui(mesh_url=glb, project_id=pid, object_id=oid)
        result["blender_open"] = opened
        return result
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
