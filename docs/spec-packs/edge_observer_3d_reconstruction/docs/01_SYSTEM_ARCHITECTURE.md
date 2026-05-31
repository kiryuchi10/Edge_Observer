# 01 System Architecture — Selected Object 3D Reconstruction

## Target architecture

```text
Webcam / Uploaded Video
   ↓
Frame Ingestion Service
   ↓
Frame Quality Gate
   - blur score
   - exposure score
   - feature count
   - motion delta
   ↓
Segmentation Service
   - face/person/object masks
   - selectable object cards
   ↓
Object Track Service
   - target_id
   - mask history
   - keypoints
   - pose confidence
   ↓
Multi-view Buffer
   - selected ROI frames
   - masks
   - camera poses
   - intrinsics
   - quality metadata
   ↓
2D Surface Atlas / Stitching Service
   - selected object unwrapped views
   - overlap graph
   - texture atlas candidates
   ↓
3D Reconstruction Service
   - point cloud generation
   - NeuralRecon / Open3D / TSDF path
   - mesh extraction
   ↓
Mesh Filter + QA Service
   - overlap consistency
   - outlier removal
   - duplicate vertex cleanup
   - normal smoothing
   - mesh score
   ↓
Export Service
   - OBJ / PLY / STL / GLB
   - Blender open/export
   ↓
Dashboard
   - Live selection
   - reconstruction status
   - mesh viewer
   - QA logs
   - Blender handoff
```

## Service separation

### apps/edge-agent
Runs on Raspberry Pi or local laptop webcam. Responsible for camera capture, local frame quality gating, optional segmentation inference, offline queue, and sync.

### apps/backend-api
Central FastAPI service. Owns API contracts, session registry, reconstruction orchestration, mesh artifacts, and dashboard serving endpoints.

### packages/vision-mapper
Reusable utilities: ROI, masks, camera intrinsics/extrinsics, pixel-to-world transform, surface atlas helpers.

### packages/object-tracker
Target selection and multi-view identity tracking. Should support object masks and face masks.

### packages/mesh-pipeline
Point cloud creation, mesh stitching, statistical overlap filtering, mesh cleanup, export.

### packages/shared-types
Pydantic and TypeScript schemas mirrored for frontend/backend contract safety.

## Data lifecycle

1. Raw frame event is append-only.
2. Segmentation output references a frame ID.
3. User selection creates a target ID.
4. Object tracker appends target observations.
5. Reconstruction session consumes target observations.
6. Mesh candidates are versioned artifacts.
7. QA decisions and filter decisions are append-only audit events.

## Non-negotiable engineering rules

- Never mix API routes and reconstruction logic.
- Never store only final mesh; store intermediate frame/mask/pose metadata.
- Every stage must emit progress over WebSocket and be queryable over REST.
- Every mesh artifact must have QA metrics.
- Every object selection must be reproducible from frame IDs and masks.
