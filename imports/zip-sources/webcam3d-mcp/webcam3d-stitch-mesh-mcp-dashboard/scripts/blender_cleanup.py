"""
Blender mesh cleanup helper.

사용법:
1. Blender 실행
2. Scripting 탭 열기
3. 이 파일 실행 또는 아래처럼 CLI 실행:
   blender --background --python scripts/blender_cleanup.py

목적:
- Open3D에서 생성된 mesh.obj를 Blender에서 정리
- scale/origin/normal/smoothing 기본 처리

TODO:
- argparse로 input/output 경로 받기
- decimate ratio UI화
- shrinkwrap/quad remesh workflow 추가
"""

import bpy
from pathlib import Path

# TODO: 프로젝트별 mesh.obj 경로로 변경하세요.
INPUT_OBJ = Path("apps/backend/meshes/YOUR_VIDEO_ID/mesh.obj")
OUTPUT_OBJ = Path("apps/backend/meshes/YOUR_VIDEO_ID/mesh_cleaned.obj")

# 기존 scene 삭제
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# OBJ import
bpy.ops.wm.obj_import(filepath=str(INPUT_OBJ))

obj = bpy.context.object
if obj is None:
    raise RuntimeError("No object imported. Check INPUT_OBJ path.")

# 원점/스케일 정리
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
obj.location = (0, 0, 0)

# normal 방향 재계산
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")

# smoothing modifier
smooth = obj.modifiers.new("light_laplacian_smooth", "SMOOTH")
smooth.factor = 0.3
smooth.iterations = 2

# polygon count 감소용 decimate modifier
# 너무 낮추면 형상 손실이 큼. 0.5~0.9 범위에서 조절.
decimate = obj.modifiers.new("light_decimate", "DECIMATE")
decimate.ratio = 0.8

# modifier 적용
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
for modifier in obj.modifiers:
    bpy.ops.object.modifier_apply(modifier=modifier.name)

# cleaned OBJ export
bpy.ops.wm.obj_export(filepath=str(OUTPUT_OBJ))
print(f"Cleaned mesh exported to {OUTPUT_OBJ}")
