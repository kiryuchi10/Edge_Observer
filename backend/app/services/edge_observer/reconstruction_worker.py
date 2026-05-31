"""Reconstruction worker: fixture demo + atlas + dot mesh pipeline."""

from __future__ import annotations

import asyncio
import sys
import uuid
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from packages.mesh_pipeline.atlas import build_observation_set, build_surface_atlas, compute_overlap_graph
from packages.mesh_pipeline.dots import build_dot_surface, dots_to_mesh, smooth_dot_surface

from .fixture_loader import frame_records, mesh_inventory_list, pipeline_fixture, session_dir
from .object_tracker import ReconstructionSession, get_track, save_session


async def _emit_progress(session_id: str, stage: str, progress: int, message: str = "") -> None:
    try:
        from app.api.routes_websocket import update_pipeline_progress
    except ImportError:
        return
    try:
        await update_pipeline_progress(session_id, stage, progress, {"message": message})
    except Exception:
        pass


async def start_selected_reconstruction(
    target_id: str,
    mode: str = "demo",
    min_views: int = 2,
) -> dict[str, Any]:
    session_id = f"recon_{uuid.uuid4().hex[:8]}"
    track = get_track(target_id)
    if not track:
        return {"status": "error", "message": f"Unknown target_id: {target_id}"}

    session = ReconstructionSession(session_id=session_id, target_id=target_id, mode=mode)
    save_session(session)

    fixture = pipeline_fixture()
    stages = fixture.get("stages", [])

    if mode == "demo":
        for st in stages:
            await _emit_progress(session_id, st["stage"], int(st.get("progress", 0)), st["stage"])
            await asyncio.sleep(0.05)
            session.stages.append(st)

        frames = frame_records().get("frames", [])
        observations = build_observation_set(frames)
        overlap = compute_overlap_graph(observations)
        atlas = build_surface_atlas(observations, overlap)
        session.overlap_graph = atlas.get("overlap_graph")
        session.atlas = atlas

        accepted = [o for o in observations if o.frame_id in atlas["accepted_views"]]
        if len(accepted) >= min_views:
            dots = build_dot_surface(accepted)
            dots = smooth_dot_surface(dots)
            mesh, mesh_stats = dots_to_mesh(dots, min_support=2)
            session.mesh_stats = mesh_stats
            if mesh is not None:
                out = session_dir(session_id) / "mesh.obj"
                try:
                    import open3d as o3d

                    o3d.io.write_triangle_mesh(str(out), mesh)
                    mesh_stats["output_path"] = str(out)
                except Exception:
                    pass

        await _emit_progress(session_id, "complete", 100, "Reconstruction finished")
        session.status = "complete"
        inv = mesh_inventory_list()
        obj = next((x for x in inv if x.get("file") == "mesh.obj"), {})
        return {
            "status": "success",
            "session_id": session_id,
            "target_id": target_id,
            "mode": mode,
            "stages": session.stages,
            "atlas": session.atlas,
            "overlap_graph": fixture.get("overlap_graph"),
            "mesh_stats": session.mesh_stats,
            "mesh_inventory_fixture": obj,
        }

    return {"status": "error", "message": f"Mode '{mode}' not implemented; use demo"}


def get_session_status(session_id: str) -> dict[str, Any]:
    from .object_tracker import get_session

    session = get_session(session_id)
    if not session:
        return {"status": "error", "message": "session not found"}
    return {
        "status": session.status,
        "session_id": session.session_id,
        "target_id": session.target_id,
        "mode": session.mode,
        "stages": session.stages,
        "atlas": session.atlas,
        "mesh_stats": session.mesh_stats,
        "overlap_graph": session.overlap_graph,
    }
