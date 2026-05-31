"""Edge Observer 3D reconstruction API (WIS-01/02/03)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..schemas.edge_observer import (
    MeshFilterRequest,
    SegmentationRunRequest,
    SelectionCreateRequest,
    StartSelectedRequest,
)
from ..services.edge_observer.fixture_loader import local_mesh_path, mesh_inventory_list
from ..services.edge_observer.mesh_filter import filter_mesh_demo
from ..services.edge_observer.mesh_quality import mesh_qa
from ..services.edge_observer.object_tracker import (
    create_target,
    get_current_target,
    get_track,
    list_tracks,
)
from ..services.edge_observer.reconstruction_worker import (
    get_session_status,
    start_selected_reconstruction,
)
from ..services.edge_observer.segmentation_service import run_segmentation

router = APIRouter(tags=["edge-observer-3d"])


@router.post("/segmentation/run")
async def segmentation_run(body: SegmentationRunRequest) -> dict:
    return run_segmentation(body.frame_id, body.mode)


@router.post("/selection/create")
async def selection_create(body: SelectionCreateRequest) -> dict:
    track = create_target(body.frame_id, body.mask_id, body.label)
    return {
        "status": "success",
        "target_id": track.target_id,
        "label": track.label,
        "status_track": track.status,
        "observations": track.observations,
        "accepted_views": track.accepted_views,
        "quality_score": track.quality_score,
    }


@router.get("/selection/current")
async def selection_current() -> dict:
    track = get_current_target()
    if not track:
        return {"status": "empty", "target": None}
    return {"status": "success", "target": track.__dict__}


@router.get("/tracks")
async def tracks_list() -> dict:
    return {"status": "success", "tracks": [t.__dict__ for t in list_tracks()]}


@router.get("/tracks/{target_id}")
async def tracks_get(target_id: str) -> dict:
    track = get_track(target_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return {"status": "success", "track": track.__dict__}


@router.post("/reconstruction/start-selected")
async def reconstruction_start(body: StartSelectedRequest) -> dict:
    return await start_selected_reconstruction(body.target_id, body.mode, body.min_views)


@router.get("/reconstruction/{session_id}")
async def reconstruction_status(session_id: str) -> dict:
    result = get_session_status(session_id)
    if result.get("status") == "error":
        raise HTTPException(status_code=404, detail=result.get("message"))
    return result


@router.get("/mesh/artifacts")
async def mesh_artifacts_list() -> dict:
    inv = mesh_inventory_list()
    artifacts = []
    for i, entry in enumerate(inv):
        fmt = entry.get("file", "").split(".")[-1]
        mesh_id = f"mesh_{i:03d}"
        local = local_mesh_path(entry.get("file", "mesh.obj"))
        artifacts.append(
            {
                "mesh_id": mesh_id,
                "format": fmt,
                "vertices": entry.get("vertices", 0),
                "faces": entry.get("faces", 0),
                "quality_score": 76.0,
                "download_url": f"/api/mesh/download/{mesh_id}?format={fmt}"
                if local.is_file()
                else None,
                "source": "disk" if local.is_file() else "fixture",
            }
        )
    return {"status": "success", "artifacts": artifacts}


@router.get("/mesh/qa/{mesh_id}")
async def mesh_qa_endpoint(mesh_id: str) -> dict:
    return mesh_qa(mesh_id)


@router.post("/mesh/filter/{mesh_id}")
async def mesh_filter_endpoint(mesh_id: str, body: MeshFilterRequest) -> dict:
    return filter_mesh_demo(mesh_id, body.min_support)


@router.get("/mesh/download/{mesh_id}")
async def mesh_download(mesh_id: str, format: str = "obj"):
    from fastapi.responses import FileResponse

    path = local_mesh_path(f"mesh.{format}")
    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Mesh file not on disk. Copy to data/meshes/fixtures/ (see fixtures/edge_observer/README.md)",
        )
    return FileResponse(path=str(path), filename=path.name, media_type="application/octet-stream")
