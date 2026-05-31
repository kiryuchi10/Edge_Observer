# Cursor Prompt — Algorithms, Mesh Filtering, and Blender Export

Branch:

```bash
git checkout develop
git pull
git checkout -b feature/mesh-filtering-blender-export
```

## Implement algorithms

Create package/module:

```text
packages/mesh-pipeline/
├─ quality.py
├─ filters.py
├─ stitch.py
├─ atlas.py
├─ blender.py
└─ tests/
```

## Required functions

- `calculate_mesh_inventory(path)`
- `safe_avg_nn_distance(pcd)`
- `merge_vertices_version_safe(mesh, eps=1e-4)`
- `statistical_overlap_filter(points, min_support=2)`
- `remove_radius_outliers(points, radius, min_neighbors)`
- `build_surface_atlas(observations)`
- `export_mesh(mesh_id, format)`
- `open_blender_with_mesh(mesh_path, blender_path=None)`

## Compatibility requirements

- Handle Open3D API differences:
  - `compute_nearest_neighbor_distance`
  - `computeNearestNeighborDistance`
  - `merge_close_vertices`
  - `merge_duplicated_vertices`
  - `remove_duplicated_vertices`

## Acceptance criteria

- Works with uploaded mesh fixtures OBJ/PLY/STL.
- Returns quality metrics.
- Blender command is generated even if Blender is not installed.
- Filtering returns before/after stats.

## Commit

```bash
git add packages apps tests docs
git commit -m "feat: add mesh filtering QA and Blender export pipeline"
git push origin feature/mesh-filtering-blender-export
```
