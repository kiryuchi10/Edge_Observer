"""
Blender mesh cleanup helper (from webcam3d-stitch-mesh-extended.zip).

Usage:
  blender --background --python scripts/blender_cleanup.py

Set paths via environment or edit defaults below.
"""

from __future__ import annotations

import os
from pathlib import Path

import bpy

REPO = Path(__file__).resolve().parent.parent
VIDEO_ID = os.environ.get("WEBCAM3D_VIDEO_ID", "YOUR_VIDEO_ID")
INPUT_OBJ = Path(
    os.environ.get(
        "WEBCAM3D_INPUT_OBJ",
        REPO / "apps" / "webcam3d-backend" / "meshes" / VIDEO_ID / "mesh.obj",
    )
)
OUTPUT_OBJ = Path(
    os.environ.get(
        "WEBCAM3D_OUTPUT_OBJ",
        REPO / "apps" / "webcam3d-backend" / "meshes" / VIDEO_ID / "mesh_cleaned.obj",
    )
)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

bpy.ops.wm.obj_import(filepath=str(INPUT_OBJ))

obj = bpy.context.object
if obj is None:
    raise RuntimeError(f"No object imported. Check path: {INPUT_OBJ}")

bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
obj.location = (0, 0, 0)

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")

smooth = obj.modifiers.new("light_laplacian_smooth", "SMOOTH")
smooth.factor = 0.3
smooth.iterations = 2

decimate = obj.modifiers.new("light_decimate", "DECIMATE")
decimate.ratio = 0.8

bpy.context.view_layer.objects.active = obj
obj.select_set(True)
for modifier in list(obj.modifiers):
    bpy.ops.object.modifier_apply(modifier=modifier.name)

OUTPUT_OBJ.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.obj_export(filepath=str(OUTPUT_OBJ))
print(f"Cleaned mesh exported to {OUTPUT_OBJ}")
