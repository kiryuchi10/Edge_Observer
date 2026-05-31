"""Wrap edge-agent mesh stitch + overlap graph."""

from __future__ import annotations

from typing import Any


def stitch_views_with_overlap(view_clouds: list[dict[str, Any]], **kwargs) -> dict[str, Any]:
    from app.services.vision.mesh_stitch import process_views

    result = process_views(view_clouds, **kwargs)
    if result.get("status") == "success":
        result["overlap_note"] = "ICP stitch with identity reference alignment (P0)"
    return result
