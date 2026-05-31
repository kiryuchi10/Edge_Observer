# Cursor Prompt — Backend Pipeline Implementation

You are working in the `kiryuchi10/Edge_Observer` repository.

Create and switch to this branch:

```bash
git checkout develop
git pull
git checkout -b feature/selected-object-3d-backend
```

## Context
The repo is an edge-first vision platform. Existing direction includes `apps/edge-agent`, `apps/backend-api`, `packages/vision-mapper`, `packages/event-engine`, `packages/doc-generator`, and `packages/shared-types`.

Uploaded reference backend has FastAPI routes for health, frame upload, reconstruction session management, metrics, and WebSocket streaming. Extend this into a selected-object 3D reconstruction backend.

## Tasks

1. Create backend modules matching `docs/02_BACKEND_DETAILED_SPEC.md`.
2. Add these new routers:
   - `segmentation.py`
   - `selection.py`
   - `tracks.py`
   - `mesh.py`
   - `blender.py`
   - `debug.py`
3. Add Pydantic schemas:
   - FrameRecord
   - MaskRecord
   - TargetSelection
   - TargetTrack
   - ReconstructionSession
   - MeshArtifact
   - PipelineEvent
4. Implement demo-mode segmentation first:
   - produce masks by simple OpenCV threshold/contour
   - include face/object mode field even if face model is not ready
5. Implement selected target lifecycle:
   - create target from mask
   - confirm target
   - append target observations
   - expose current target
6. Implement mesh artifact listing:
   - scan `data/meshes`
   - calculate vertex/face counts for obj/ply/stl using trimesh if installed
   - return quality metadata
7. Add WebSocket progress events for every reconstruction stage.
8. Keep all routes thin; put logic in service classes.
9. Add tests for frame quality, target selection, mesh inventory, and debug state.

## Acceptance criteria

- `uvicorn app.main:app --reload` runs.
- `/api/health` works.
- `/api/segmentation/run` returns demo masks.
- `/api/selection/create` creates a target.
- `/api/reconstruction/start-selected` creates a session in demo mode.
- `/api/mesh/artifacts` lists fixture meshes.
- WebSocket emits stage progress.

## Commit

```bash
git add apps packages tests docs
git commit -m "feat: add selected-object 3D reconstruction backend pipeline"
git push origin feature/selected-object-3d-backend
```
