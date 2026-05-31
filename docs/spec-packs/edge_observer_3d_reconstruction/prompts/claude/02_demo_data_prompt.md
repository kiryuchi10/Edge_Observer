# Claude Prompt — Extract Demo Data and Build Fixture-Driven UI

Use the supplied assets as design/fixture references:

- `assets/demo_frames/neucon_demo_overview.png`
- `assets/mesh_inventory/mesh_inventory.json`

## Task
Build mock fixtures and UI states from the demonstration:

1. Demo pipeline: input video with camera poses → 3D reconstruction.
2. Show this pipeline in Overview and Reconstruction Lab.
3. Use mesh inventory metrics for Mesh QA page.
4. Add fixture cards for OBJ, PLY, STL, and pointcloud output.
5. Make the UI clearly show:
   - selected object tracking
   - multiple accepted views
   - rejected blurry views
   - pose graph
   - stitching overlap
   - mesh filtering
   - Blender export

## Important
Do not hide internal states. Add an “Advanced / Debug” expansion panel on every major page.

## Output
Commit UI and fixture changes to:

```bash
feature/demo-fixtures-dashboard-data
```

Commit message:

```bash
git commit -m "feat: add demo-driven fixtures and reconstruction UI states"
```
