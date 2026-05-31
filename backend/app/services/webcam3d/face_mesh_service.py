"""Build 3D face-region meshes from 2D polygon selections and collect training samples."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from uuid import uuid4

import numpy as np
import open3d as o3d

from app.services.webcam3d.config import FACE_MESH_TRAINING_DIR, MODEL_DIR
from app.services.webcam3d.modeling_service import _metric, _new_project_id
from app.services.webcam3d.file_utils import ensure_dir

# Relative extrusion depth per facial region category (normalized face scale).
CATEGORY_DEPTH: Dict[str, float] = {
    "forehead": 0.06,
    "eye": 0.05,
    "nose": 0.14,
    "mouth": 0.10,
    "cheek": 0.08,
    "jaw": 0.05,
    "guide": 0.04,
}

FACE_SCALE = 2.0


def _norm_to_xy(x: float, y: float) -> tuple[float, float]:
    """Map normalized video coords [0,1] to a centered face plane."""
    return ((x - 0.5) * FACE_SCALE, (0.5 - y) * FACE_SCALE)


def _extrude_polygon(
    indices: List[int],
    landmarks: List[dict],
    category: str,
) -> o3d.geometry.TriangleMesh:
    depth = CATEGORY_DEPTH.get(category, 0.06)
    pts = [_norm_to_xy(float(landmarks[i]["x"]), float(landmarks[i]["y"])) for i in indices]
    n = len(pts)
    if n < 3:
        raise ValueError("Polygon needs at least 3 landmarks")

    verts: List[List[float]] = []
    for x, y in pts:
        verts.append([x, y, 0.0])
    for x, y in pts:
        verts.append([x, y, -depth])

    faces: List[List[int]] = []
    # Front cap (fan triangulation).
    for i in range(1, n - 1):
        faces.append([0, i, i + 1])
    # Back cap (reversed winding).
    for i in range(1, n - 1):
        faces.append([n, n + i + 1, n + i])
    # Side walls.
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = i, j, n + j, n + i
        faces.append([a, b, c])
        faces.append([a, c, d])

    mesh = o3d.geometry.TriangleMesh()
    mesh.vertices = o3d.utility.Vector3dVector(np.asarray(verts, dtype=np.float64))
    mesh.triangles = o3d.utility.Vector3iVector(np.asarray(faces, dtype=np.int32))
    mesh.compute_vertex_normals()
    return mesh


def _write_grouped_obj(path: Path, parts: List[tuple[str, o3d.geometry.TriangleMesh]]) -> None:
    """Write one OBJ with named object groups (o ...) per face region."""
    lines: List[str] = ["# face regions"]
    v_offset = 0
    for name, mesh in parts:
        mesh.compute_vertex_normals()
        safe = re.sub(r"[^\w\-]+", "-", name.strip()) or "region"
        lines.append(f"o {safe}")
        verts = np.asarray(mesh.vertices)
        for v in verts:
            lines.append(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}")
        tris = np.asarray(mesh.triangles)
        for t in tris:
            a, b, c = (int(t[0]) + 1 + v_offset, int(t[1]) + 1 + v_offset, int(t[2]) + 1 + v_offset)
            lines.append(f"f {a} {b} {c}")
        v_offset += len(verts)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_face_region_meshes(
    project_id: str,
    object_id: str,
    parts: List[tuple[str, o3d.geometry.TriangleMesh]],
) -> Dict[str, str]:
    """Export grouped OBJ (labeled parts) plus merged PLY/STL for compatibility."""
    out_dir = MODEL_DIR / project_id
    ensure_dir(out_dir)
    obj_path = out_dir / f"{object_id}.obj"
    _write_grouped_obj(obj_path, parts)

    merged = _merge_meshes([m for _, m in parts])
    merged.compute_vertex_normals()
    ply_path = out_dir / f"{object_id}.ply"
    stl_path = out_dir / f"{object_id}.stl"
    o3d.io.write_triangle_mesh(str(ply_path), merged)
    o3d.io.write_triangle_mesh(str(stl_path), merged)

    return {
        "obj": f"/api/modeling/projects/{project_id}/files/{object_id}.obj",
        "ply": f"/api/modeling/projects/{project_id}/files/{object_id}.ply",
        "stl": f"/api/modeling/projects/{project_id}/files/{object_id}.stl",
    }


def _merge_meshes(parts: List[o3d.geometry.TriangleMesh]) -> o3d.geometry.TriangleMesh:
    if not parts:
        raise ValueError("No mesh parts to merge")
    if len(parts) == 1:
        return parts[0]

    all_verts: List[np.ndarray] = []
    all_faces: List[np.ndarray] = []
    offset = 0
    for part in parts:
        v = np.asarray(part.vertices)
        t = np.asarray(part.triangles) + offset
        all_verts.append(v)
        all_faces.append(t)
        offset += len(v)

    merged = o3d.geometry.TriangleMesh()
    merged.vertices = o3d.utility.Vector3dVector(np.vstack(all_verts))
    merged.triangles = o3d.utility.Vector3iVector(np.vstack(all_faces))
    merged.compute_vertex_normals()
    return merged


def _landmarks_as_dicts(landmarks: List[dict]) -> List[dict]:
    indexed = sorted(landmarks, key=lambda p: int(p["id"]))
    max_id = max(int(p["id"]) for p in indexed)
    out = [{"id": i, "x": 0.5, "y": 0.5} for i in range(max_id + 1)]
    for p in indexed:
        out[int(p["id"])] = {"id": int(p["id"]), "x": float(p["x"]), "y": float(p["y"])}
    return out


def save_training_sample(payload: dict) -> str:
    """Persist labeled face selection for future auto-mesh model training."""
    ensure_dir(FACE_MESH_TRAINING_DIR)
    sample_id = str(uuid4())
    record = {
        "sample_id": sample_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        **payload,
    }
    path = FACE_MESH_TRAINING_DIR / f"{sample_id}.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return sample_id


def build_face_mesh_from_selection(
    landmarks: List[dict],
    polygons: List[dict],
    selected_polygon_ids: List[str],
    project_id: Optional[str] = None,
    save_training_sample_flag: bool = False,
    video_id: Optional[str] = None,
    refine_in_blender: bool = False,
    export_format: str = "glb",
) -> dict:
    if not selected_polygon_ids:
        raise ValueError("Select at least one face polygon (nose, eyes, cheeks, etc.)")

    lm = _landmarks_as_dicts(landmarks)
    poly_by_id = {p["id"]: p for p in polygons}
    parts: List[tuple[str, o3d.geometry.TriangleMesh]] = []
    built_regions: List[str] = []
    region_labels: Dict[str, str] = {}

    for poly_id in selected_polygon_ids:
        poly = poly_by_id.get(poly_id)
        if not poly:
            raise ValueError(f"Unknown polygon id: {poly_id}")
        label = str(poly.get("label") or poly_id)
        parts.append((poly_id, _extrude_polygon(poly["indices"], lm, str(poly.get("category", "guide")))))
        built_regions.append(poly_id)
        region_labels[poly_id] = label

    for _, part in parts:
        part.translate((0, 0, 0.05))

    pid = _new_project_id(project_id)
    object_id = f"face-{str(uuid4())[:8]}"
    files = _write_face_region_meshes(pid, object_id, parts)
    mesh = _merge_meshes([m for _, m in parts])

    sample_id = None
    if save_training_sample_flag:
        sample_id = save_training_sample({
            "video_id": video_id,
            "landmarks": landmarks,
            "polygons": polygons,
            "selected_polygon_ids": selected_polygon_ids,
            "built_regions": built_regions,
            "project_id": pid,
            "object_id": object_id,
            "source": "interactive_selection",
        })

    blender_result = None
    if refine_in_blender:
        from app.services.webcam3d.blender_service import refine_project_mesh
        blender_result = refine_project_mesh(pid, object_id, export_format=export_format)
        if blender_result.get("status") == "success" and blender_result.get("files"):
            files = {**files, **blender_result["files"]}

    notes = [
        "2D selected polygons extruded into lightweight 3D patches.",
        "Save training samples to train an auto face-mesh model later.",
    ]
    if refine_in_blender:
        notes.append("Blender headless refine attempted (smooth + decimate).")

    return {
        "project_id": pid,
        "object_id": object_id,
        "primitive": "face_regions",
        "command": f"build face mesh: {', '.join(built_regions)}",
        "files": files,
        "metrics": _metric(mesh),
        "built_regions": built_regions,
        "region_labels": region_labels,
        "training_sample_id": sample_id,
        "blender": blender_result,
        "notes": notes,
    }
