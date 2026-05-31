# 04 Algorithms and Data Extraction Specification

## Core algorithm pipeline

```text
1. Frame quality filtering
2. Segmentation mask generation
3. User target selection
4. Target tracking across frames
5. Multi-view pose estimation
6. 2D surface stitching / atlas generation
7. Point cloud or TSDF reconstruction
8. Mesh extraction
9. Mesh stitching and overlap filtering
10. Mesh QA and Blender export
```

## Boundary and selected object features

For each selected object observation, compute:

- frame_id
- target_id
- mask_id
- bbox x/y/w/h
- mask area
- perimeter
- centroid
- aspect ratio
- solidity
- circularity
- edge clearance
- average RGB/HSV
- ORB feature count inside mask
- pose matrix
- pose confidence
- blur score
- visibility score
- overlap score with previous accepted views

## Statistical overlap filtering

Use a voting-like consistency filter:

1. Align all candidate point clouds/meshes into a common coordinate frame.
2. For every point/voxel, count how many views support the same surface region.
3. Remove points with support count below threshold.
4. Remove points whose normal direction disagrees with local neighbors.
5. Remove points outside expected target bbox/volume.
6. Reconstruct mesh from remaining high-confidence surface.

Suggested thresholds:

- min_view_support = 2 for MVP
- min_view_support = 3+ for high-quality mode
- normal_angle_threshold = 35 degrees
- radius_outlier_neighbors = 16
- statistical_outlier_std_ratio = 2.0

## Demo data extracted from upload

- The uploaded GIF has been saved as `assets/demo_frames/neucon_demo_overview.png`.
- Mesh metrics were extracted to `assets/mesh_inventory/mesh_inventory.json`.
- Mesh fixture files from the upload should be copied into `data/meshes/fixtures/` in the actual repo.

## Data models

### FrameRecord
```json
{
  "frame_id": "frame_001",
  "timestamp_ms": 0,
  "image_url": "/api/frames/frame_001/image",
  "blur_score": 120.4,
  "brightness_mean": 118.2,
  "feature_count": 420,
  "usable": true
}
```

### MaskRecord
```json
{
  "mask_id": "mask_001",
  "frame_id": "frame_001",
  "class_name": "face",
  "confidence": 0.91,
  "bbox": [120, 80, 240, 260],
  "area": 32000,
  "centroid": [210, 180]
}
```

### TargetTrack
```json
{
  "target_id": "target_face_001",
  "label": "selected_face",
  "status": "tracking",
  "observations": 24,
  "accepted_views": 9,
  "quality_score": 82.5
}
```

### MeshArtifact
```json
{
  "mesh_id": "mesh_001",
  "session_id": "recon_001",
  "format": "obj",
  "vertices": 5421,
  "faces": 10625,
  "quality_score": 76.0,
  "download_url": "/api/mesh/mesh_001/download?format=obj"
}
```
