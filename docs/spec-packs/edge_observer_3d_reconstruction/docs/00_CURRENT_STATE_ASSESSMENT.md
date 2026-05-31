# 00 Current State Assessment — Edge_Observer + Uploaded NeuralRecon/Webcam Demo

## 1. Observed repository direction
The public `kiryuchi10/Edge_Observer` repository is positioned as an edge-first experimental vision and auto-documentation platform for Raspberry Pi with optional MCU trigger nodes. The current README describes `edge_reader` as an integration base combining `visionMapper`-style ROI/calibration/coordinate logic with edge runtime ingestion, event logging, OCR triggers, and report generation.

The repo structure shown publicly includes `apps`, `configs`, `docs`, `docker`, `frontend`, `packages`, `scripts`, and `tests`. The README proposes `apps/edge-agent`, `apps/backend-api`, `packages/vision-mapper`, `packages/event-engine`, `packages/doc-generator`, and `packages/shared-types`. The implementation principles are thin API routes, append-only raw event records, explicit schemas/contracts, and queue-based deferred sync for unstable networks.

## 2. Uploaded `neuralrecon_webcam_3d.zip` status
The uploaded backend is a FastAPI service named `NeuralRecon 3D Dashboard API` with routers:

- `/api/health`
- `/api/frames`
- `/api/reconstruction`
- `/api/metrics`
- `/api/stream`

It already contains:

- Webcam capture via OpenCV.
- ORB-based lightweight pose estimation idea.
- Fragment buffering with multiple views.
- NeuralRecon worker wrapper with demo fallback when NeuralRecon imports fail.
- WebSocket camera preview.
- WebSocket reconstruction logs.
- Static serving for generated meshes.
- Frame upload and blur-score quality metric.
- Pipeline stage metadata.

## 3. Uploaded `files (20).zip` status
This package contains P0 fix notes for Edge Reader / mesh stitching:

- Stitch alignment length mismatch fix using identity alignment for the reference mesh.
- Open3D nearest-neighbor API compatibility fix.
- Open3D vertex deduplication compatibility fix.
- Missing `stitch_views` alias fix.
- Missing WebSocket progress updates in reconstruction endpoint.

These fixes imply the current project needs robust mesh stitch API boundaries, Open3D version compatibility wrappers, and progress streaming.

## 4. Uploaded `mesh_outputs (3).zip` status
Mesh output artifacts include:

- `mesh.obj`
- `mesh.ply`
- `mesh.stl`
- `pointcloud.ply`

Inventory from this pack is stored in `assets/mesh_inventory/mesh_inventory.json`. The OBJ/PLY/STL mesh files appear to contain the same mesh topology: 5421 vertices and 10625 faces. This should be used as the initial fixture for frontend 3D viewer, mesh QA, and Blender export testing.

## 5. Major gap against the user's target workflow
The current demo is close to a reconstruction API skeleton, but it is not yet a complete selected-object reconstruction system. Missing pieces:

1. Live selectable object/face segmentation UI.
2. Persistent object track ID across frames.
3. User-confirmed selection state.
4. Multi-view selected ROI buffer.
5. Pose confidence filtering per selected object.
6. 2D unwrapped surface/atlas generation.
7. Statistical overlap filtering for mesh consistency.
8. Mesh quality scoring and cleanup pipeline.
9. Blender handoff/open-in-Blender button.
10. Dashboard pages for hidden parts: frame buffer, pose graph, object tracks, mesh candidates, filter decisions, export history.

## 6. Recommended repositioning
Rename the feature track as:

`Edge Observer 3D: Selected Object Reconstruction Workbench`

System objective:

`Live webcam → object/face segmentation → user selects target → target tracking across frames → multi-view frame/pose buffer → 2D surface atlas + point cloud generation → mesh stitching/filtering → high-resolution mesh export to Blender.`

## 7. Immediate P0 development priorities

1. Stabilize backend async call in reconstruction callback.
2. Add segmentation route and selected target model.
3. Add object track registry.
4. Add frame quality gate: blur, occlusion, pose delta, mask IoU, feature count.
5. Add mesh QA route reading OBJ/PLY/STL metrics.
6. Add frontend pages: Live Select, Reconstruction Lab, Mesh QA, Blender Export, Pipeline Debug.
7. Add WebSocket progress events for every stage.
8. Add Kiro specs and Cursor/Claude branch prompts.
