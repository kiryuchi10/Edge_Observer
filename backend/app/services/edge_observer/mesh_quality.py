"""Mesh QA from fixtures + optional local OBJ."""

from __future__ import annotations

import json
from typing import Any

from .fixture_loader import FIXTURE_DIR, local_mesh_path, mesh_inventory_list


def mesh_qa(mesh_id: str = "mesh_001") -> dict[str, Any]:
    inv = mesh_inventory_list()
    obj_entry = next((x for x in inv if x.get("file") == "mesh.obj"), inv[0] if inv else {})
    pipeline = json.loads((FIXTURE_DIR / "pipeline_fixtures.json").read_text(encoding="utf-8"))
    qa = pipeline.get("mesh_qa", {})

    local = local_mesh_path("mesh.obj")
    live: dict[str, Any] = {}
    if local.is_file():
        try:
            import sys
            from pathlib import Path

            repo = Path(__file__).resolve().parents[4]
            if str(repo) not in sys.path:
                sys.path.insert(0, str(repo))
            from packages.mesh_pipeline.quality import calculate_mesh_inventory

            live = calculate_mesh_inventory(local)
        except Exception as exc:
            live = {"error": str(exc)}

    return {
        "mesh_id": mesh_id,
        "vertices": live.get("vertices") or obj_entry.get("vertices", 0),
        "faces": live.get("faces") or obj_entry.get("faces", 0),
        "bounds": live.get("bounds") or obj_entry.get("bounds"),
        "quality_score": qa.get("quality_score", 76.0),
        "watertight": qa.get("watertight", False),
        "connected_components": qa.get("connected_components", 3),
        "non_manifold_edges": qa.get("non_manifold_edges", 12),
        "dot_count": pipeline.get("stages", [{}])[5].get("points_after_filter", 11240)
        if len(pipeline.get("stages", [])) > 5
        else 11240,
        "bumpiness_score": 12.5,
        "source": "live" if live.get("vertices") else "fixture",
    }
