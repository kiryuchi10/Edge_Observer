"""Blender export helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def export_mesh(mesh: Any, output_path: str | Path, fmt: str = "obj") -> dict[str, Any]:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import open3d as o3d

        ok = o3d.io.write_triangle_mesh(str(path), mesh)
        return {"status": "success" if ok else "error", "output_path": str(path), "format": fmt}
    except Exception as exc:
        return {"status": "error", "message": str(exc), "output_path": str(path)}


def open_blender_with_mesh(mesh_path: str | Path, blender_path: str | None = None) -> dict[str, Any]:
    import os
    import subprocess

    path = Path(mesh_path)
    exe = blender_path or os.getenv("BLENDER_EXECUTABLE") or os.getenv("BLENDER_EXECUTABLE_PATH") or "blender"
    command = [exe, str(path.resolve())] if path.is_file() else [exe]
    try:
        proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"status": "success", "command": command, "pid": proc.pid}
    except Exception as exc:
        return {"status": "error", "message": str(exc), "command": command}
