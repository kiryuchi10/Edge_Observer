# Edge Observer — fixture-only demo data (no videos / meshes in git)

Binary mesh files are **not** stored here. Only JSON metadata and one overview PNG (< 100 KiB).

## Copy mesh binaries locally (optional, gitignored)

Place uploaded mesh outputs under:

```text
data/meshes/fixtures/
  mesh.obj
  mesh.ply
  mesh.stl
  pointcloud.ply
```

Expected topology (from spec pack inventory): **5421 vertices, 10625 faces**.

## Files in this folder (committed)

| File | Purpose |
|------|---------|
| `mesh_inventory.json` | QA metrics for Mesh QA page / tests |
| `pipeline_fixtures.json` | Frame/mask/track/session states (no image bytes) |
| `frame_records.json` | Accepted vs rejected views for UI debug panels |
| `neucon_demo_overview.png` | Overview wireframe reference (from spec pack) |

## Spec pack source

Full implementation docs and prompts:

`docs/spec-packs/edge_observer_3d_reconstruction/`

Original zip: `C:\Users\user\Downloads\edge_observer_3d_reconstruction_spec_pack.zip`

## Claude entry point

`docs/claude/00_EDGE_OBSERVER_CLAUDE_MASTER.md`
