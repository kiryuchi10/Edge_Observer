from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse

from app.services.webcam3d.config import MODEL_DIR, ALLOWED_MODEL_EXTENSIONS
from app.schemas.webcam3d.modeling_schema import ModelingCommandRequest, PrimitiveRequest
from app.services.webcam3d.modeling_service import run_modeling_command, make_primitive, _write_mesh, upload_existing_model, _metric
from app.services.webcam3d.file_utils import get_file_extension
from uuid import uuid4

router = APIRouter()

@router.post("/command")
def modeling_command(req: ModelingCommandRequest):
    """Natural-language command endpoint. Examples: 'make circle radius 2', 'make cube size 3'."""
    try:
        return run_modeling_command(req.command, req.project_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/primitive")
def primitive(req: PrimitiveRequest):
    """Structured primitive creation endpoint for frontend buttons."""
    try:
        project_id = req.project_id or str(uuid4())
        object_id = str(uuid4())[:8]
        mesh, primitive_name, notes = make_primitive(
            req.primitive,
            radius=req.radius,
            height=req.height,
            width=req.width,
            depth=req.depth,
            size=req.size,
            segments=req.segments,
        )
        files = _write_mesh(project_id, object_id, mesh)
        return {
            "project_id": project_id,
            "object_id": object_id,
            "primitive": primitive_name,
            "command": f"create {req.primitive}",
            "files": files,
            "metrics": _metric(mesh),
            "notes": notes,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/upload-mesh")
async def upload_mesh(file: UploadFile = File(...), project_id: str | None = Form(default=None)):
    """Upload OBJ/PLY/STL to the modeling workspace so the dashboard can preview/export it."""
    ext = get_file_extension(file.filename)
    if ext not in ALLOWED_MODEL_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported model file: {ext}")
    content = await file.read()
    return upload_existing_model(project_id, file.filename, content)

@router.get("/projects/{project_id}/files/{filename}")
def model_file(project_id: str, filename: str):
    path = MODEL_DIR / project_id / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Model file not found")
    return FileResponse(str(path), filename=filename, media_type="application/octet-stream")
