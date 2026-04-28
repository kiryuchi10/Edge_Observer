# 04. AI Model Detailed Specification

## Overall AI Pipeline

```text
RGB / Depth Image
  -> Object Detection / Segmentation
  -> RoI / Object Crop
  -> Grasp Candidate Generation
  -> Grasp Quality Estimation
  -> Action Model
  -> Servo Control
  -> Telemetry Feedback
```

## Dataset Summary

Data domain: robotics

Data types:

- sensor
- image
- video
- text

Data formats:

- PCD
- JPG
- PNG
- JSON

Labeling types:

- 3D cuboid for PCD
- segmentation for images
- keypoints for images

Dataset year and volume:

- 2023
- product 3D data: 150,000 samples
- product 2D data: 150,000 samples
- robot-arm action image data: 100,000 samples

Service use case:

- logistics process automation through product grasping robot-arm control technology

## Model 1 — Object Detection / Segmentation

### Recommended Model
Mask R-CNN

### Purpose
Detect objects and generate pixel-level masks.

### Input

- RGB image
- optional depth image

### Output

```json
{
  "objects": [
    {
      "class_id": "box",
      "bbox": [120, 80, 260, 210],
      "mask_rle": "...",
      "score": 0.94
    }
  ]
}
```

### Training Split

```text
train : validation : test = 8 : 1 : 1
```

### Metrics

- mAP bbox
- mAP mask
- IoU
- precision/recall
- failure rate by object class

### Dashboard Metrics

- segmentation IoU
- detection confidence
- class-level failure rate
- camera blur score
- lighting quality score

## Model 2 — Grasp Quality Estimation

### Recommended Model
Modified GQ-CNN

### Purpose
Estimate probability of successful grasp for each candidate grasp pose.

### Baseline
Classic GQ-CNN uses depth image as input. This project should extend it to support:

- depth image
- RGB image
- optional segmentation mask

### Input

```json
{
  "rgb_crop": "JPG/PNG crop",
  "depth_crop": "depth patch",
  "mask_crop": "optional segmentation mask",
  "candidate_grasp": {
    "x": 130,
    "y": 92,
    "angle_deg": 35,
    "depth_mm": 420,
    "gripper_type": "finger"
  }
}
```

### Output

```json
{
  "quality_score": 0.87,
  "confidence": 0.91,
  "rank": 1,
  "recommended": true
}
```

### Metrics

- grasp success rate
- pickup rate
- top-1 grasp success
- top-5 candidate success
- false positive grasp prediction
- latency p95

## Model 3 — Robot Area Detection

### Recommended Model
InternImage or CNN-based semantic segmentation model

### Purpose
Detect robot body/arm area and surrounding obstacle area.

### Use Cases

- obstacle avoidance
- trajectory generation
- reinforcement learning state input
- robot state monitoring
- abnormal arm posture detection

### Input

- RGB image
- robot camera image
- optional joint telemetry

### Output

```json
{
  "robot_mask": "8-bit PNG mask",
  "obstacle_mask": "8-bit PNG mask",
  "confidence": 0.92
}
```

### Metrics

- semantic IoU
- robot body mask accuracy
- obstacle recall
- failure rate in occlusion

## Edge Deployment

### Export Targets

- ONNX for portability
- TensorRT for Jetson acceleration
- INT8 quantization for latency improvement

### Edge KPI Targets

| Metric | Target |
|---|---|
| segmentation latency | < 80 ms |
| grasp quality inference | < 50 ms |
| total perception pipeline | < 150 ms |
| model load time | < 5 s |
| camera FPS | > 15 FPS |

## Model Versioning

Each deployed model should include:

```json
{
  "model_name": "gqcnn_rgbd",
  "model_version": "v1.3.0",
  "model_hash": "sha256:...",
  "dataset_version": "robotics-2023-v1",
  "training_commit": "git_sha",
  "export_format": "onnx",
  "edge_target": "jetson_orin_nano",
  "metrics": {
    "success_rate": 0.94,
    "latency_p95_ms": 115,
    "iou": 0.88
  }
}
```

## Failure Case Analysis

| Symptom | Possible Cause | Dashboard Evidence |
|---|---|---|
| Low IoU | bad lighting, blur, wrong mask | frame + mask overlay |
| Low confidence | drift, unseen object | confidence trend |
| High latency | thermal throttling, GPU load | CPU/GPU temp chart |
| Servo jitter | mechanical load, power issue | current + jitter graph |
| Pickup fail | wrong angle/depth | grasp vector snapshot |

## Release Gate Integration

Model promotion should fail if:

- IoU < 0.85
- grasp success < 0.93
- pickup rate < 0.90
- latency p95 > 150 ms
- drift PSI > 0.20
- servo jitter above threshold
