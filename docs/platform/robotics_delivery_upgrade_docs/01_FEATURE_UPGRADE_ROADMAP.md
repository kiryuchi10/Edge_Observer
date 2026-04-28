# 01. Feature Upgrade Roadmap

## Upgrade Strategy
Prioritize features that make the system look like a deployable robotics fleet platform rather than a demo-only dashboard.

## P0 — Must-Have Delivery Features

### 1. Real Hardware Command Path
Add complete command path:

```text
Dashboard Button
  -> FastAPI /api/control/command
  -> Redis pub/sub or MQTT
  -> Edge Agent on Raspberry Pi / Jetson
  -> ESP32 / Arduino serial or WebSocket
  -> Servo motor action
  -> ACK telemetry back to backend
```

Required commands:

- E_STOP
- RESUME
- HOME
- CALIBRATE
- PICK
- RELEASE
- SET_SERVO_ANGLE
- SET_GRIP_FORCE

### 2. MCU ACK and Watchdog Panel
Dashboard should show:

- Last command
- Last ACK time
- ACK latency
- Watchdog reset count
- MCU firmware version
- Board type: ESP32 / Arduino / Raspberry Pi / Jetson
- Serial or WebSocket connection state

### 3. Health Check Drawer
Add real-time health panel:

- Backend API health
- PostgreSQL health
- Redis health
- Edge-agent health
- MCU health
- Camera health
- Ingest lag
- Queue depth
- Last 50 errors

### 4. Release Gate Evidence Pack
For every canary deployment, store:

- Gate pass/fail result
- Metric values
- Thresholds
- Robot IDs included
- Model hash
- Config hash
- Git commit
- Time window
- Failure samples

## P1 — High-Value Improvements

### 5. AI Model Lineage Viewer
Models page should include:

- Mask R-CNN object detection model
- GQ-CNN grasp quality model
- InternImage robot area segmentation model
- Dataset version
- Train/validation/test split
- Metrics trend
- Confusion/IoU placeholder
- Edge compatibility: ONNX/TensorRT/INT8

### 6. Triage Bundle Generator
Bundle should collect:

- Camera frames
- Segmentation mask
- Grasp candidates
- Servo current logs
- MCU logs
- Edge-agent logs
- Docker logs
- Kubernetes pod logs
- System metrics
- Config/model version

### 7. Dataset Explorer Upgrade
Dataset viewer should show:

- PCD/JPG/PNG/JSON counts
- 3D cuboid labels
- Segmentation masks
- Keypoint labels
- Success/fail distribution
- Object category distribution
- Gripper type distribution

## P2 — Portfolio Polish

### 8. Guided Demo Mode
Create a guided story:

1. Fleet detects drop in success rate.
2. Live Run shows low confidence grasp.
3. Telemetry shows servo jitter spike.
4. Triage classifies mechanical root cause.
5. Deployment gate blocks model promotion.
6. Rollback returns fleet to stable baseline.

### 9. Interview Evidence Page
Add a page called `Delivery Evidence`:

- Before/after KPI
- MTTR trend
- Rollback history
- Gate history
- Failure mode distribution
- What I designed / built / validated

## Suggested Sprint Plan

### Sprint 1
- Command API
- ControlPanel frontend
- MCU ACK schema
- Edge-agent command listener

### Sprint 2
- Health Drawer
- Error log stream
- Triage bundle API
- Release gate evidence persistence

### Sprint 3
- AI model lineage page
- Dataset explorer upgrade
- Edge deployment documentation

### Sprint 4
- HIL validation
- Failure injection
- Portfolio demo script
