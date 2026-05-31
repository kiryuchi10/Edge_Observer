import math
import re
from pathlib import Path
from uuid import uuid4
from typing import Dict, Tuple, Optional

import numpy as np
import open3d as o3d

from app.services.webcam3d.config import MODEL_DIR
from app.services.webcam3d.file_utils import ensure_dir


def _new_project_id(project_id: Optional[str] = None) -> str:
    return project_id or str(uuid4())


def _metric(mesh: o3d.geometry.TriangleMesh) -> Dict[str, int]:
    return {"vertex_count": len(mesh.vertices), "triangle_count": len(mesh.triangles)}


def _write_mesh(project_id: str, object_id: str, mesh: o3d.geometry.TriangleMesh) -> Dict[str, str]:
    out_dir = MODEL_DIR / project_id
    ensure_dir(out_dir)
    mesh.compute_vertex_normals()
    paths = {
        "obj": out_dir / f"{object_id}.obj",
        "ply": out_dir / f"{object_id}.ply",
        "stl": out_dir / f"{object_id}.stl",
    }
    for path in paths.values():
        o3d.io.write_triangle_mesh(str(path), mesh)
    return {k: f"/api/modeling/projects/{project_id}/files/{v.name}" for k, v in paths.items()}


def create_disk(radius: float = 1.0, height: float = 0.05, segments: int = 96) -> o3d.geometry.TriangleMesh:
    """Create a thin cylinder. This is the practical mesh version of a CAD 'circle'."""
    mesh = o3d.geometry.TriangleMesh.create_cylinder(
        radius=radius, height=height, resolution=segments
    )
    mesh.translate((0, 0, -height / 2))
    return mesh


def create_ring(radius: float = 1.0, tube_radius: float = 0.08, segments: int = 96) -> o3d.geometry.TriangleMesh:
    """Generate a torus-like ring without requiring Blender."""
    verts, faces = [], []
    tube_segments = max(12, segments // 4)
    for i in range(segments):
        theta = 2 * math.pi * i / segments
        center = np.array([radius * math.cos(theta), radius * math.sin(theta), 0.0])
        radial = np.array([math.cos(theta), math.sin(theta), 0.0])
        zaxis = np.array([0.0, 0.0, 1.0])
        for j in range(tube_segments):
            phi = 2 * math.pi * j / tube_segments
            p = center + tube_radius * math.cos(phi) * radial + tube_radius * math.sin(phi) * zaxis
            verts.append(p.tolist())
    for i in range(segments):
        ni = (i + 1) % segments
        for j in range(tube_segments):
            nj = (j + 1) % tube_segments
            a = i * tube_segments + j
            b = ni * tube_segments + j
            c = ni * tube_segments + nj
            d = i * tube_segments + nj
            faces.append([a, b, c]); faces.append([a, c, d])
    mesh = o3d.geometry.TriangleMesh()
    mesh.vertices = o3d.utility.Vector3dVector(np.asarray(verts))
    mesh.triangles = o3d.utility.Vector3iVector(np.asarray(faces, dtype=np.int32))
    return mesh


def make_primitive(primitive: str, **params) -> Tuple[o3d.geometry.TriangleMesh, str, list]:
    p = primitive.lower().strip()
    notes = []
    if p in ["circle", "disk"]:
        mesh = create_disk(float(params.get("radius", 1.0)), float(params.get("height", 0.05)), int(params.get("segments", 96)))
        notes.append("'circle' is exported as a very thin cylinder because OBJ/STL are mesh surfaces, not pure 2D CAD curves.")
        return mesh, "circle", notes
    if p in ["ring", "torus", "donut"]:
        mesh = create_ring(float(params.get("radius", 1.0)), float(params.get("tube_radius", 0.08)), int(params.get("segments", 96)))
        return mesh, "ring", notes
    if p in ["cube", "box"]:
        size = float(params.get("size", 1.0))
        mesh = o3d.geometry.TriangleMesh.create_box(width=size, height=size, depth=size)
        mesh.translate((-size/2, -size/2, -size/2))
        return mesh, "cube", notes
    if p in ["cylinder"]:
        mesh = o3d.geometry.TriangleMesh.create_cylinder(
            radius=float(params.get("radius", 1.0)),
            height=float(params.get("height", 1.0)),
            resolution=int(params.get("segments", 96)),
        )
        return mesh, "cylinder", notes
    if p in ["sphere", "ball"]:
        mesh = o3d.geometry.TriangleMesh.create_sphere(radius=float(params.get("radius", 1.0)), resolution=int(params.get("segments", 48)))
        return mesh, "sphere", notes
    raise ValueError(f"Unsupported primitive: {primitive}")


def _number_after(pattern: str, text: str, default: float) -> float:
    m = re.search(pattern, text, flags=re.I)
    return float(m.group(1)) if m else default


def _has_named(text: str, name: str) -> bool:
    return re.search(rf"\b{re.escape(name)}\s*[:=]?\s*[0-9.]+", text, flags=re.I) is not None


def _normalize_params(primitive: str, raw: Dict[str, float | str | int]) -> Dict[str, float | int]:
    """Map friendly UI tokens (e.g. size) to shape-specific parameters."""
    p = str(raw["primitive"]).lower()
    radius = float(raw.get("radius", 1.0))
    height = float(raw.get("height", 0.2))
    size = float(raw.get("size", 1.0))
    segments = int(raw.get("segments", 96))
    tube_radius = float(raw.get("tube_radius", 0.08))

    if p in ("circle", "disk"):
        text = str(raw.get("_source_text", ""))
        if not _has_named(text, "radius") and _has_named(text, "size"):
            radius = size
        if not _has_named(text, "height"):
            height = 0.05
        return {"radius": radius, "height": max(height, 0.001), "segments": segments}

    if p == "cylinder":
        text = str(raw.get("_source_text", ""))
        if not _has_named(text, "radius") and _has_named(text, "size"):
            radius = size
        if not _has_named(text, "height"):
            height = size if _has_named(text, "size") else 2.0
        return {"radius": radius, "height": max(height, 0.001), "segments": segments}

    if p in ("sphere", "ball"):
        if not _has_named(str(raw.get("_source_text", "")), "radius") and _has_named(
            str(raw.get("_source_text", "")), "size"
        ):
            radius = size
        return {"radius": radius, "segments": min(segments, 64)}

    if p in ("cube", "box"):
        return {"size": size}

    if p in ("ring", "torus", "donut"):
        return {"radius": radius, "tube_radius": tube_radius, "segments": segments}

    return {"radius": radius, "height": height, "size": size, "segments": segments, "tube_radius": tube_radius}


def parse_command(command: str) -> Dict[str, float | str | int]:
    text = command.lower().strip()
    primitive = None
    for key in ["circle", "disk", "ring", "torus", "cube", "box", "cylinder", "sphere", "ball"]:
        if key in text:
            primitive = key
            break
    if primitive is None:
        primitive = "circle"
    raw = {
        "primitive": primitive,
        "_source_text": text,
        "radius": _number_after(r"radius\s*[:=]?\s*([0-9.]+)", text, 1.0),
        "height": _number_after(r"height\s*[:=]?\s*([0-9.]+)", text, 0.2),
        "size": _number_after(r"size\s*[:=]?\s*([0-9.]+)", text, 1.0),
        "segments": int(_number_after(r"segments\s*[:=]?\s*([0-9.]+)", text, 96)),
        "tube_radius": _number_after(r"tube\s*[:=]?\s*([0-9.]+)", text, 0.08),
    }
    return {"primitive": primitive, **_normalize_params(primitive, raw)}


def run_modeling_command(command: str, project_id: Optional[str] = None) -> dict:
    params = parse_command(command)
    project_id = _new_project_id(project_id)
    object_id = str(uuid4())[:8]
    kw = {k: v for k, v in params.items() if k not in ("primitive", "_source_text")}
    mesh, primitive, notes = make_primitive(str(params["primitive"]), **kw)
    files = _write_mesh(project_id, object_id, mesh)
    return {
        "project_id": project_id,
        "object_id": object_id,
        "primitive": primitive,
        "command": command,
        "files": files,
        "metrics": _metric(mesh),
        "notes": notes,
    }


def upload_existing_model(project_id: Optional[str], filename: str, content: bytes) -> dict:
    project_id = _new_project_id(project_id)
    out_dir = MODEL_DIR / project_id
    ensure_dir(out_dir)
    safe_name = Path(filename).name
    path = out_dir / safe_name
    path.write_bytes(content)
    return {
        "project_id": project_id,
        "filename": safe_name,
        "url": f"/api/modeling/projects/{project_id}/files/{safe_name}",
    }
