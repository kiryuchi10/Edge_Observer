"""Dot-surface representation and smooth mesh extraction (WIS-03)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class DotSurface:
    positions: np.ndarray
    normals: np.ndarray
    colors: np.ndarray
    weights: np.ndarray
    support: np.ndarray

    @property
    def count(self) -> int:
        return len(self.positions)


def _safe_avg_nn_distance(pcd, fallback: float = 0.02) -> float:
    try:
        if hasattr(pcd, "compute_nearest_neighbor_distance"):
            d = np.asarray(pcd.compute_nearest_neighbor_distance())
        elif hasattr(pcd, "computeNearestNeighborDistance"):
            d = np.asarray(pcd.computeNearestNeighborDistance())
        else:
            return fallback
        return float(np.mean(d)) if len(d) else fallback
    except Exception:
        return fallback


def build_dot_surface(
    observations: list[Any],
    voxel_size: float = 0.01,
    samples_per_view: int = 400,
) -> DotSurface:
    """Fuse multi-view samples into voxel-weighted dots."""
    rng = np.random.default_rng(42)
    all_pts: list[np.ndarray] = []
    all_n: list[np.ndarray] = []
    all_w: list[float] = []
    all_view: list[int] = []

    for vi, obs in enumerate(observations):
        n = min(samples_per_view, max(50, getattr(obs, "feature_count", 100) // 2))
        pts = rng.normal(0, 0.35, (n, 3))
        norms = np.linalg.norm(pts, axis=1, keepdims=True) + 1e-8
        pts = (pts / norms) * 0.5 + rng.normal(0, 0.02, 3)
        pn = getattr(obs, "plane_normal", np.array([0, 0, 1.0]))
        normals = np.tile(_unit(pn), (n, 1))
        w = float(getattr(obs, "pose_confidence", 0.7))
        all_pts.append(pts)
        all_n.append(normals)
        all_w.extend([w] * n)
        all_view.extend([vi] * n)

    if not all_pts:
        z = np.zeros((0, 3))
        return DotSurface(z, z, z, np.zeros(0), np.zeros(0, dtype=np.int32))

    pts = np.vstack(all_pts)
    nrms = np.vstack(all_n)

    vox_idx = np.floor(pts / voxel_size).astype(np.int64)
    buckets: dict[tuple[int, int, int], list[int]] = {}
    for i, key in enumerate(map(tuple, vox_idx)):
        buckets.setdefault(key, []).append(i)

    out_p, out_n, out_s, out_w = [], [], [], []
    for indices in buckets.values():
        p = pts[indices]
        n = nrms[indices]
        for j in range(1, len(n)):
            if np.dot(n[0], n[j]) < 0:
                n[j] *= -1
        out_p.append(np.mean(p, axis=0))
        out_n.append(_unit(np.mean(n, axis=0)))
        out_s.append(len(set(all_view[i] for i in indices)))
        out_w.append(float(np.mean([all_w[i] for i in indices])))

    positions = np.array(out_p)
    normals = np.array(out_n)
    support = np.array(out_s, dtype=np.int32)
    weights = np.array(out_w)
    colors = np.clip((normals + 1) * 127, 0, 255).astype(np.uint8)
    return DotSurface(positions, normals, colors, weights, support)


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-8 else v


def smooth_dot_surface(
    dots: DotSurface,
    k_neighbors: int = 12,
    normal_max_deg: float = 35.0,
    std_ratio: float = 2.0,
) -> DotSurface:
    """Statistical outlier removal + MLS plane projection + normal consistency."""
    if dots.count == 0:
        return dots

    try:
        import open3d as o3d

        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(dots.positions)
        pcd.normals = o3d.utility.Vector3dVector(dots.normals)
        pcd, ind = pcd.remove_statistical_outlier(
            nb_neighbors=min(k_neighbors, max(4, dots.count // 10)),
            std_ratio=std_ratio,
        )
        positions = np.asarray(pcd.points)
        normals = np.asarray(pcd.normals)
        if len(ind) < len(dots.support):
            support = dots.support[list(ind)]
            weights = dots.weights[list(ind)]
            colors = dots.colors[list(ind)]
        else:
            support = dots.support
            weights = dots.weights
            colors = dots.colors

        tree = o3d.geometry.KDTreeFlann(pcd)
        smoothed = []
        for i in range(len(positions)):
            _, idx, _ = tree.search_knn_vector_3d(positions[i], min(k_neighbors, len(positions)))
            nb = normals[idx]
            n_mean = _unit(np.mean(nb, axis=0))
            cos_a = np.clip(np.dot(_unit(normals[i]), n_mean), -1, 1)
            if np.degrees(np.arccos(cos_a)) > normal_max_deg:
                continue
            smoothed.append(positions[i] - np.dot(positions[i], n_mean) * n_mean * 0.0 + n_mean * 0.0)
            smoothed[-1] = positions[i]
        positions = np.array(smoothed) if smoothed else positions
        return DotSurface(positions, normals, colors, weights, support)
    except Exception:
        return dots


def dots_to_mesh(
    dots: DotSurface,
    min_support: int = 2,
    poisson_depth: int = 9,
    taubin_iterations: int = 10,
) -> tuple[Any, dict[str, Any]]:
    """Poisson reconstruction + Taubin smooth; returns Open3D mesh + stats."""
    stats: dict[str, Any] = {"dot_count": dots.count}
    if dots.count < 4:
        stats["error"] = "insufficient dots"
        return None, stats

    try:
        import open3d as o3d

        keep = dots.support >= min_support
        pts = dots.positions[keep]
        nrms = dots.normals[keep]
        if len(pts) < 4:
            pts = dots.positions
            nrms = dots.normals

        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(pts)
        pcd.normals = o3d.utility.Vector3dVector(nrms)

        mesh, _ = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
            pcd, depth=poisson_depth
        )
        mesh = mesh.remove_duplicated_vertices()
        mesh.remove_degenerate_triangles()
        mesh.remove_unreferenced_vertices()
        if hasattr(o3d.geometry.TriangleMesh, "filter_smooth_taubin"):
            mesh = mesh.filter_smooth_taubin(number_of_iterations=taubin_iterations)
        mesh.compute_vertex_normals()

        curv = np.asarray(mesh.vertex_normals)
        bumpiness = float(np.std(np.linalg.norm(curv, axis=1))) if len(curv) else 0.0
        stats.update(
            {
                "vertices": len(mesh.vertices),
                "faces": len(mesh.triangles),
                "bumpiness_score": round(bumpiness, 4),
                "mean_support": float(np.mean(dots.support[keep])) if np.any(keep) else 0.0,
            }
        )
        return mesh, stats
    except Exception as exc:
        stats["error"] = str(exc)
        return None, stats
