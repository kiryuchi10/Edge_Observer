"""Edge Observer mesh pipeline: atlas stitch, dot surfaces, filters, QA."""

from .quality import calculate_mesh_inventory
from .atlas import (
    Observation,
    build_observation_set,
    build_surface_atlas,
    compute_overlap_graph,
    select_accepted_views,
)
from .dots import DotSurface, build_dot_surface, dots_to_mesh, smooth_dot_surface
from .filters import (
    merge_vertices_version_safe,
    prune_mesh_by_view_support,
    statistical_overlap_filter,
)

__all__ = [
    "calculate_mesh_inventory",
    "Observation",
    "build_observation_set",
    "build_surface_atlas",
    "compute_overlap_graph",
    "select_accepted_views",
    "DotSurface",
    "build_dot_surface",
    "smooth_dot_surface",
    "dots_to_mesh",
    "statistical_overlap_filter",
    "merge_vertices_version_safe",
    "prune_mesh_by_view_support",
]
