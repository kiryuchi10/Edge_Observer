"""Trimesh GLB export with repair steps."""

from __future__ import annotations

import uuid
from pathlib import Path

import numpy as np

from ..recon_config import recon_settings


class MeshExporter:
    def __init__(self, output_dir: Path | None = None) -> None:
        self.output_dir = Path(output_dir or recon_settings.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_glb(
        self,
        verts: np.ndarray,
        faces: np.ndarray,
        normals: np.ndarray | None = None,
    ) -> tuple[Path, str]:
        import trimesh

        mesh = trimesh.Trimesh(
            vertices=verts,
            faces=faces,
            vertex_normals=normals,
            process=True,
        )
        try:
            mesh = trimesh.smoothing.filter_taubin(mesh, lamb=0.5, nu=-0.53, iterations=10)
        except Exception:
            pass
        trimesh.repair.fix_normals(mesh)
        try:
            trimesh.repair.fill_holes(mesh)
        except Exception:
            pass

        mesh_id = uuid.uuid4().hex[:8]
        out = self.output_dir / f"recon_{mesh_id}.glb"
        mesh.export(str(out))
        return out, mesh_id
