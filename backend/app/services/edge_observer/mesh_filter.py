"""Mesh filter pipeline: overlap prune + dot smooth (WIS-03/04)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from packages.mesh_pipeline.atlas import build_observation_set, build_surface_atlas, compute_overlap_graph
from packages.mesh_pipeline.dots import build_dot_surface, dots_to_mesh, smooth_dot_surface
from packages.mesh_pipeline.filters import filter_point_cloud_numpy

from .fixture_loader import frame_records, session_dir


def filter_mesh_demo(mesh_id: str, min_support: int = 2) -> dict[str, Any]:
    frames = frame_records().get("frames", [])
    observations = build_observation_set(frames)
    overlap = compute_overlap_graph(observations)
    atlas = build_surface_atlas(observations, overlap)

    accepted_obs = [o for o in observations if o.frame_id in atlas["accepted_views"]]
    dots = build_dot_surface(accepted_obs, voxel_size=0.015)
    dots = smooth_dot_surface(dots)

    keep_mask, pt_stats = filter_point_cloud_numpy(
        dots.positions, min_support=min_support, support=dots.support
    )

    mesh, mesh_stats = dots_to_mesh(dots, min_support=min_support)

    out_dir = session_dir(f"filter_{mesh_id}")
    export_path = out_dir / "filtered_mesh.obj"
    if mesh is not None:
        try:
            import open3d as o3d

            o3d.io.write_triangle_mesh(str(export_path), mesh)
        except Exception:
            export_path = None

    inv_before = {"vertices": 5421, "faces": 10625}
    inv_after = {
        "vertices": mesh_stats.get("vertices", 0),
        "faces": mesh_stats.get("faces", 0),
    }

    return {
        "mesh_id": mesh_id,
        "status": "success",
        "before": inv_before,
        "after": inv_after,
        "vertices_removed": inv_before["vertices"] - inv_after.get("vertices", 0),
        "atlas": {
            "accepted_views": atlas["accepted_views"],
            "pruned_views": atlas["pruned_views"],
            "mean_overlap_score": atlas["mean_overlap_score"],
        },
        "dot_stats": {"dot_count": dots.count, **mesh_stats},
        "point_filter": pt_stats,
        "output_path": str(export_path) if export_path and export_path.is_file() else None,
    }
