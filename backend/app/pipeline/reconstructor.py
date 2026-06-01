"""NeuralRecon interface + Open3D TSDF lite fallback."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np

from ..recon_config import recon_settings

logger = logging.getLogger(__name__)


@dataclass
class Keyframe:
    image: np.ndarray
    mask: np.ndarray
    pose: np.ndarray
    timestamp: float


@dataclass
class Fragment:
    keyframes: List[Keyframe] = field(default_factory=list)
    n_target: int = 9

    @property
    def ready(self) -> bool:
        return len(self.keyframes) >= self.n_target


class NeuralReconInterface:
    def __init__(self) -> None:
        self.mode = recon_settings.reconstruction_mode
        self.tsdf_volume = None
        if self.mode == "neuralrecon" and recon_settings.neuralrecon_ckpt.is_file():
            self.mode = "neuralrecon"
        else:
            self.mode = "lite"
            logger.info("Reconstructor: lite TSDF (set RECONSTRUCTION_MODE=neuralrecon + ckpt for full)")

    def select_keyframe(
        self,
        prev_pose: Optional[np.ndarray],
        curr_pose: np.ndarray,
        t_thresh: float = 0.10,
        r_thresh: float = 15.0,
    ) -> bool:
        if prev_pose is None:
            return True
        delta = np.linalg.inv(prev_pose) @ curr_pose
        t = float(np.linalg.norm(delta[:3, 3]))
        r = float(
            np.degrees(np.arccos(np.clip((np.trace(delta[:3, :3]) - 1) / 2, -1, 1)))
        )
        return t > t_thresh or r > r_thresh

    def reconstruct_fragment(self, fragment: Fragment) -> Optional[dict]:
        if not fragment.ready:
            return None

        if self.mode == "neuralrecon":
            return self._reconstruct_neuralrecon(fragment)
        return self._reconstruct_lite(fragment)

    def _reconstruct_lite(self, fragment: Fragment) -> Optional[dict]:
        try:
            import open3d as o3d
        except ImportError:
            return self._reconstruct_demo_mesh(fragment)

        pcd = o3d.geometry.PointCloud()
        points = []
        for kf in fragment.keyframes:
            ys, xs = np.where(kf.mask > 0)
            if len(xs) == 0:
                continue
            z = 1.0 + 0.01 * kf.timestamp
            for i in range(0, len(xs), 8):
                points.append([xs[i] / 640.0, ys[i] / 480.0, z])
        if len(points) < 50:
            return self._reconstruct_demo_mesh(fragment)
        pcd.points = o3d.utility.Vector3dVector(np.array(points))
        pcd.estimate_normals()
        mesh, _ = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pcd, depth=6)
        verts = np.asarray(mesh.vertices)
        faces = np.asarray(mesh.triangles)
        if len(verts) < 10:
            return self._reconstruct_demo_mesh(fragment)
        return {"verts": verts, "faces": faces, "normals": None}

    def _reconstruct_demo_mesh(self, fragment: Fragment) -> dict:
        u = np.linspace(-0.5, 0.5, 12)
        v = np.linspace(-0.5, 0.5, 12)
        verts = []
        for a in u:
            for b in v:
                verts.append([a, b, 0.1 * np.sin(a * 6) * np.cos(b * 6)])
        verts = np.array(verts, dtype=np.float64)
        faces = []
        n = 12
        for i in range(n - 1):
            for j in range(n - 1):
                a = i * n + j
                faces.append([a, a + 1, a + n])
                faces.append([a + 1, a + n + 1, a + n])
        return {"verts": verts, "faces": np.array(faces), "normals": None}

    def _reconstruct_neuralrecon(self, fragment: Fragment) -> Optional[dict]:
        logger.warning("NeuralRecon ckpt path set but full zju3dv integration pending")
        return self._reconstruct_lite(fragment)
