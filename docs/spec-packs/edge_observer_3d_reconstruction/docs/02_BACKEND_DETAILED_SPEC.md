# 02 Backend Detailed Specification

## Backend module tree

```text
apps/backend-api/app/
├─ main.py
├─ api/
│  ├─ health.py
│  ├─ frames.py
│  ├─ stream.py
│  ├─ segmentation.py
│  ├─ selection.py
│  ├─ tracks.py
│  ├─ reconstruction.py
│  ├─ mesh.py
│  ├─ blender.py
│  └─ debug.py
├─ schemas/
│  ├─ frame.py
│  ├─ segmentation.py
│  ├─ selection.py
│  ├─ track.py
│  ├─ reconstruction.py
│  ├─ mesh.py
│  └─ events.py
├─ services/
│  ├─ frame_store.py
│  ├─ frame_quality.py
│  ├─ segmentation_service.py
│  ├─ object_tracker.py
│  ├─ pose_estimator.py
│  ├─ surface_atlas.py
│  ├─ reconstruction_worker.py
│  ├─ mesh_stitch.py
│  ├─ mesh_filter.py
│  ├─ mesh_quality.py
│  ├─ blender_export.py
│  └─ event_bus.py
└─ core/
   ├─ config.py
   └─ logging.py
```

## Required backend endpoints

### Frame endpoints

- `POST /api/frames/upload`
- `GET /api/frames/recent?n=50`
- `GET /api/frames/{frame_id}`
- `GET /api/frames/{frame_id}/image`
- `GET /api/frames/{frame_id}/quality`

### Segmentation endpoints

- `POST /api/segmentation/run`
- `GET /api/segmentation/{frame_id}`
- `GET /api/segmentation/{frame_id}/masks`

### Selection endpoints

- `POST /api/selection/create`
- `GET /api/selection/current`
- `POST /api/selection/{target_id}/confirm`
- `POST /api/selection/{target_id}/cancel`

### Track endpoints

- `GET /api/tracks`
- `GET /api/tracks/{target_id}`
- `GET /api/tracks/{target_id}/observations`

### Reconstruction endpoints

- `POST /api/reconstruction/start-selected`
- `POST /api/reconstruction/stop/{session_id}`
- `GET /api/reconstruction/{session_id}`
- `GET /api/reconstruction/{session_id}/logs`
- `GET /api/reconstruction/{session_id}/stages`

### Mesh endpoints

- `GET /api/mesh/artifacts`
- `GET /api/mesh/{mesh_id}/qa`
- `POST /api/mesh/{mesh_id}/filter`
- `POST /api/mesh/{mesh_id}/export`
- `GET /api/mesh/{mesh_id}/download?format=obj|ply|stl|glb`

### Blender endpoints

- `POST /api/blender/open`
- `POST /api/blender/import-mesh`
- `GET /api/blender/status`

## Core algorithms to implement

### Frame quality gate

Compute:

- blur score: Laplacian variance
- brightness mean/std
- ORB/SIFT feature count
- segmentation mask area ratio
- pose delta from previous accepted frame
- occlusion score from mask discontinuity

Reject frames when:

- blur too low
- mask area too small or too large
- pose change too small compared with already accepted views
- pose confidence too low

### Selected target tracker

Use:

- mask IoU between frames
- keypoint matching inside selected ROI
- centroid displacement
- color histogram similarity
- optional face landmarks for face-specific tracking

### 2D surface atlas/stitching

For each selected object observation:

1. Crop ROI using mask bbox.
2. Apply mask alpha.
3. Estimate local homography when enough keypoints exist.
4. Warp ROI to atlas plane.
5. Store overlap score and visibility score.

### Mesh stitching/filtering

Implement robust sequence:

1. Convert accepted observations to point clouds or TSDF fragments.
2. Align fragments using identity for reference + ICP for others.
3. Build overlap graph.
4. Remove statistically inconsistent points using:
   - radius outlier removal
   - statistical outlier removal
   - overlap count threshold
   - normal consistency threshold
5. Merge close vertices.
6. Recompute normals.
7. Export mesh.

### Mesh QA metrics

Compute:

- vertex count
- face count
- bounding box
- watertight flag
- connected component count
- average edge length
- non-manifold edge count where available
- surface area
- volume if watertight
- quality score 0-100

## Backend Definition of Done

- All endpoints documented with Pydantic response models.
- WebSocket progress is emitted for each stage.
- Mesh fixture from uploaded `mesh_outputs` can be listed and displayed.
- `start-selected` works in demo mode without NeuralRecon installed.
- Unit tests cover quality gate, feature extraction, mesh inventory, and selection lifecycle.
