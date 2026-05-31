"""Statistical overlap filtering and mesh pruning."""

from __future__ import annotations

from typing import Any

import numpy as np


def statistical_overlap_filter(
    points: np.ndarray,
    support_counts: np.ndarray,
    min_support: int = 2,
) -> np.ndarray:
    """Keep points with multi-view support >= min_support."""
    if len(points) == 0:
        return np.zeros(0, dtype=bool)
    return support_counts >= min_support


def remove_radius_outliers(
    points: np.ndarray,
    radius: float = 0.05,
    min_neighbors: int = 4,
) -> np.ndarray:
    """Return boolean mask of inlier points (numpy fallback)."""
    if len(points) < min_neighbors + 1:
        return np.ones(len(points), dtype=bool)
    try:
        import open3d as o3d

        pcd = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
        _, ind = pcd.remove_radius_outlier(nb_points=min_neighbors, radius=radius)
        mask = np.zeros(len(points), dtype=bool)
        mask[list(ind)] = True
        return mask
    except Exception:
        return np.ones(len(points), dtype=bool)


def merge_vertices_version_safe(mesh, eps: float = 1e-4):
    """Open3D version-safe vertex merge."""
    if hasattr(mesh, "merge_close_vertices"):
        mesh.merge_close_vertices(eps)
    elif hasattr(mesh, "merge_duplicated_vertices"):
        mesh.merge_duplicated_vertices()
    else:
        mesh.remove_duplicated_vertices()
    return mesh


def prune_mesh_by_view_support(
    vertices: np.ndarray,
    support: np.ndarray,
    min_support: int = 2,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Remove vertices below support threshold; return kept mask + stats."""
    before = len(vertices)
    keep = statistical_overlap_filter(vertices, support, min_support=min_support)
    after = int(np.sum(keep))
    return keep, {
        "vertices_before": before,
        "vertices_after": after,
        "vertices_removed": before - after,
    }


def filter_point_cloud_numpy(
    points: np.ndarray,
    min_support: int = 2,
    support: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Filter point array; generate unit support if not provided."""
    n = len(points)
    if support is None:
        support = np.ones(n, dtype=np.int32)
    keep = statistical_overlap_filter(points, support, min_support=min_support)
    stats = {
        "points_before": n,
        "points_after": int(np.sum(keep)),
        "points_removed": n - int(np.sum(keep)),
    }
    return keep, stats
