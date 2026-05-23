"""Blender integration (late phase) ??headless export via bpy scripts."""

from __future__ import annotations

import asyncio
import os
import tempfile
from typing import Any

from ...core.config import settings


async def export_3d_late(pointcloud_data: dict[str, Any], export_format: str) -> dict[str, Any]:
    exe = settings.blender_executable_path
    if not exe or not os.path.isfile(exe):
        return {"status": "error", "message": f"Blender not found: {exe}"}

    proc = await asyncio.create_subprocess_exec(
        exe, "--version",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        return {"status": "error", "message": (stderr or b"").decode(errors="replace")}

    blender_version = (stdout or b"").decode(errors="replace").strip().split("\n")[0]

    out_dir = settings.models_3d_dir
    os.makedirs(out_dir, exist_ok=True)
    filename = f"export_{len(pointcloud_data.get('vertices', []))}_{export_format}"
    ext = export_format.lower()
    output_path = os.path.join(out_dir, f"{filename}.{ext}")

    script = _build_blender_script(pointcloud_data, output_path, export_format)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(script)
        script_path = f.name

    try:
        proc = await asyncio.create_subprocess_exec(
            exe, "--background", "--python", script_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            return {
                "status": "error",
                "message": (stderr or b"").decode(errors="replace"),
                "blender_version": blender_version,
            }

        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            return {
                "status": "success",
                "phase": "late",
                "blender_version": blender_version,
                "export_format": export_format,
                "vertex_count": len(pointcloud_data.get("vertices", [])),
                "output_path": output_path,
                "file_size_bytes": file_size,
            }
        else:
            return {
                "status": "warning",
                "blender_version": blender_version,
                "message": "Blender script completed but output not found",
                "stdout": (stdout or b"").decode(errors="replace"),
            }
    finally:
        os.unlink(script_path)


def _build_blender_script(data: dict[str, Any], output_path: str, export_format: str) -> str:
    vertices = data.get("vertices", [])
    faces = data.get("faces", [])

    script = f"""
import bpy

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

mesh = bpy.data.meshes.new("PointCloudMesh")
obj = bpy.data.objects.new("PointCloud", mesh)
bpy.context.collection.objects.link(obj)

mesh.vertices.clear()
for v in {vertices}:
    mesh.vertices.add(1)
    mesh.vertices[-1].co = (v[0], v[1], v[2])

mesh.polygons.clear()
for face in {faces}:
    mesh.polygons.add(1)
    mesh.polygons[-1].vertices = face

mesh.update()
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

output_path = r"{output_path}"
fmt = "{export_format.lower()}"

if fmt == "glb":
    bpy.ops.export_scene.gltf(filepath=output_path, export_format='GLB')
elif fmt == "fbx":
    bpy.ops.export_scene.fbx(filepath=output_path)
elif fmt == "obj":
    bpy.ops.export_scene.obj(filepath=output_path)
elif fmt == "ply":
    bpy.ops.export_mesh.ply(filepath=output_path)
elif fmt == "stl":
    bpy.ops.export_mesh.stl(filepath=output_path)
else:
    bpy.ops.export_scene.gltf(filepath=output_path, export_format='GLB')

print(f"EXPORT_SUCCESS={{output_path}}")
"""
    return script


async def get_blender_version() -> dict[str, Any]:
    exe = settings.blender_executable_path
    if not exe or not os.path.isfile(exe):
        return {"status": "error", "message": f"Blender not found: {exe}"}

    proc = await asyncio.create_subprocess_exec(
        exe, "--version",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        return {"status": "error", "message": (stderr or b"").decode(errors="replace")}

    return {"status": "success", "version": (stdout or b"").decode(errors="replace").strip()}
