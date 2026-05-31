"""Headless Blender refinement for Webcam3D meshes."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import open3d as o3d

from app.services.webcam3d.config import BLENDER_EXECUTABLE_PATH, MODEL_DIR

DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 4.5\blender-launcher.exe"


def resolve_blender_path(explicit: str | None = None) -> str | None:
    candidate = (
        explicit
        or BLENDER_EXECUTABLE_PATH
        or os.environ.get("BLENDER_EXECUTABLE")
        or os.environ.get("BLENDER_EXECUTABLE_PATH")
        or DEFAULT_BLENDER
    )
    return candidate if candidate and Path(candidate).is_file() else None


def _build_refine_script(input_obj: Path, output_path: Path, export_format: str) -> str:
    fmt = export_format.lower()
    return f'''
import bpy
from pathlib import Path

input_obj = Path(r"{input_obj}")
output_path = Path(r"{output_path}")
output_path.parent.mkdir(parents=True, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

try:
    bpy.ops.wm.obj_import(filepath=str(input_obj))
except AttributeError:
    bpy.ops.import_scene.obj(filepath=str(input_obj))

obj = bpy.context.active_object
if obj is None:
    raise RuntimeError("Blender import failed")

bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
obj.location = (0, 0, 0)
bpy.ops.object.shade_smooth()

decimate = obj.modifiers.new("decimate", "DECIMATE")
decimate.ratio = 0.85
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.modifier_apply(modifier=decimate.name)

fmt = "{fmt}"
if fmt == "glb":
    bpy.ops.export_scene.gltf(filepath=str(output_path), export_format="GLB")
elif fmt == "fbx":
    bpy.ops.export_scene.fbx(filepath=str(output_path))
elif fmt == "stl":
    bpy.ops.export_mesh.stl(filepath=str(output_path))
elif fmt == "ply":
    bpy.ops.export_mesh.ply(filepath=str(output_path))
else:
    try:
        bpy.ops.wm.obj_export(filepath=str(output_path))
    except AttributeError:
        bpy.ops.export_scene.obj(filepath=str(output_path))

print(f"BLENDER_REFINE_SUCCESS={{output_path}}")
'''


def refine_mesh_file(
    input_obj: Path,
    output_path: Path,
    export_format: str = "glb",
    blender_path: str | None = None,
) -> dict[str, Any]:
    """Run Blender headless to smooth/decimate an OBJ and export final mesh."""
    exe = resolve_blender_path(blender_path)
    if not exe:
        return {"status": "skipped", "message": "Blender executable not found"}

    if not input_obj.is_file():
        return {"status": "error", "message": f"Input OBJ not found: {input_obj}"}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    script = _build_refine_script(input_obj, output_path, export_format)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(script)
        script_path = f.name

    try:
        proc = subprocess.run(
            [exe, "--background", "--python", script_path],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        if proc.returncode != 0:
            return {
                "status": "error",
                "message": (proc.stderr or proc.stdout or "Blender refine failed").strip()[-800:],
            }
        if not output_path.is_file():
            return {"status": "error", "message": "Blender finished but output file missing"}
        return {
            "status": "success",
            "output_path": str(output_path),
            "file_size_bytes": output_path.stat().st_size,
            "export_format": export_format,
        }
    except subprocess.TimeoutExpired:
        return {"status": "error", "message": "Blender refine timed out"}
    finally:
        Path(script_path).unlink(missing_ok=True)


def mesh_to_blender_payload(mesh: o3d.geometry.TriangleMesh) -> dict[str, Any]:
    vertices = np.asarray(mesh.vertices).tolist()
    faces = np.asarray(mesh.triangles).tolist()
    return {"vertices": vertices, "faces": faces}


def resolve_mesh_path(
    mesh_url: str | None = None,
    project_id: str | None = None,
    object_id: str | None = None,
    video_id: str | None = None,
    filename: str = "mesh.obj",
) -> Path | None:
    """Map API URL or ids to a file under MODEL_DIR / MESH_DIR."""
    from app.services.webcam3d.config import MESH_DIR, MODEL_DIR

    if project_id and object_id:
        for ext in (".glb", ".obj", ".ply", ".stl"):
            p = MODEL_DIR / project_id / f"{object_id}{ext}"
            if p.is_file():
                return p
            p2 = MODEL_DIR / project_id / f"{object_id}_refined{ext}"
            if p2.is_file():
                return p2
    if video_id:
        p = MESH_DIR / video_id / filename
        if p.is_file():
            return p
        for name in ("mesh.obj", "mesh.ply", "mesh.stl"):
            p2 = MESH_DIR / video_id / name
            if p2.is_file():
                return p2
    if mesh_url:
        rel = mesh_url.split("/api/", 1)[-1] if "/api/" in mesh_url else mesh_url.lstrip("/")
        if rel.startswith("modeling/projects/"):
            parts = rel.split("/")
            # modeling/projects/{pid}/files/{file}
            if len(parts) >= 4 and parts[2] == "files":
                p = MODEL_DIR / parts[1] / parts[3]
                if p.is_file():
                    return p
        if rel.startswith("mesh/"):
            parts = rel.split("/")
            if len(parts) >= 3:
                p = MESH_DIR / parts[1] / parts[2]
                if p.is_file():
                    return p
    return None


def open_mesh_in_blender_gui(
    mesh_url: str | None = None,
    project_id: str | None = None,
    object_id: str | None = None,
    video_id: str | None = None,
    filename: str = "mesh.obj",
    blender_path: str | None = None,
) -> dict[str, Any]:
    """Launch Blender GUI with the mesh file (Windows: blender-launcher.exe path)."""
    exe = resolve_blender_path(blender_path)
    if not exe:
        return {
            "status": "error",
            "message": "Blender not found. Set BLENDER_EXECUTABLE_PATH in .env",
        }

    path = resolve_mesh_path(mesh_url, project_id, object_id, video_id, filename)
    if not path:
        return {"status": "error", "message": "Mesh file not found on disk"}

    try:
        subprocess.Popen(
            [exe, str(path.resolve())],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
        return {
            "status": "success",
            "message": f"Opened Blender with {path.name}",
            "path": str(path),
            "blender": exe,
        }
    except Exception as exc:
        return {"status": "error", "message": str(exc)}


def refine_project_mesh(
    project_id: str,
    object_id: str,
    export_format: str = "glb",
    blender_path: str | None = None,
) -> dict[str, Any]:
    """Refine an existing project OBJ via Blender and return relative API URLs."""
    obj_path = MODEL_DIR / project_id / f"{object_id}.obj"
    if not obj_path.is_file():
        return {"status": "error", "message": f"OBJ not found for {project_id}/{object_id}"}

    ext = export_format.lower()
    out_name = f"{object_id}_refined.{ext}"
    out_path = MODEL_DIR / project_id / out_name
    result = refine_mesh_file(obj_path, out_path, export_format=ext, blender_path=blender_path)
    if result.get("status") != "success":
        return result

    return {
        **result,
        "project_id": project_id,
        "object_id": object_id,
        "files": {
            ext: f"/api/modeling/projects/{project_id}/files/{out_name}",
            "obj": f"/api/modeling/projects/{project_id}/files/{object_id}.obj",
        },
    }
