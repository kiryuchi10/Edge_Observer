"""Mesh inventory / QA metrics from OBJ/PLY/STL on disk."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _parse_obj_counts(path: Path) -> tuple[int, int]:
    vertices = faces = 0
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("v "):
                vertices += 1
            elif line.startswith("f "):
                faces += 1
    return vertices, faces


def _parse_ply_counts(path: Path) -> tuple[int, int]:
    text = path.read_text(encoding="utf-8", errors="replace")
    v = re.search(r"element vertex (\d+)", text)
    f = re.search(r"element face (\d+)", text)
    return (int(v.group(1)) if v else 0, int(f.group(1)) if f else 0)


def calculate_mesh_inventory(path: str | Path) -> dict[str, Any]:
    """Return vertex/face counts and bounds when parseable."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(path)

    suffix = p.suffix.lower()
    vertices = faces = 0
    bounds: list[list[float]] | None = None

    if suffix == ".obj":
        vertices, faces = _parse_obj_counts(p)
    elif suffix == ".ply":
        vertices, faces = _parse_ply_counts(p)
    elif suffix == ".stl":
        vertices, faces = _parse_obj_counts(p) if False else (0, 0)
        try:
            import numpy as np

            with p.open("rb") as f:
                data = f.read()
            if b"vertex" in data[:200].lower() or len(data) > 84:
                tri_count = max(0, (len(data) - 84) // 50) if data[:5] != b"solid" else 0
                faces = tri_count
                vertices = faces * 3
        except Exception:
            pass

    try:
        import open3d as o3d

        mesh = o3d.io.read_triangle_mesh(str(p))
        if mesh.has_vertices():
            vertices = len(mesh.vertices)
            faces = len(mesh.triangles)
            bb = mesh.get_axis_aligned_bounding_box()
            bounds = [bb.min_bound.tolist(), bb.max_bound.tolist()]
    except Exception:
        pass

    return {
        "file": p.name,
        "path": str(p.resolve()),
        "size_bytes": p.stat().st_size,
        "vertices": vertices,
        "faces": faces,
        "bounds": bounds,
    }
