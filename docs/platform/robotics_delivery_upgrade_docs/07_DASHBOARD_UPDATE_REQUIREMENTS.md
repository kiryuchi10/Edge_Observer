# 07. Dashboard Update Requirements

## Dashboard Priority
The dashboard is the first priority because it demonstrates the delivery system visually and connects backend, robot, model, telemetry, release gate, and triage.

## Required Pages

## 1. Fleet Overview
Purpose: 10-second decision screen.

Show:

- total robots
- online/offline count
- grasp success rate
- pickup rate
- segmentation IoU
- latency p95
- servo jitter RMS
- camera FPS
- active incidents
- current deployment status

Table columns:

```text
Robot | Status | Seg IoU | Grasp Success | Pickup Rate | Lat p95 | Jitter | FPS | Gate | Version | Last Error
```

## 2. Robot Detail
Purpose: inspect one robot.

Panels:

- robot identity/version badges
- KPI cards
- telemetry chart
- sensor status
- recent picks
- error logs
- command history
- MCU ACK status

## 3. Live Run
Purpose: live robot operation.

Panels:

- camera/WebRTC/MJPEG frame
- segmentation overlay
- bbox overlay
- grasp vector overlay
- depth heatmap overlay
- selected object panel
- pickability gauge
- top-5 grasp candidates
- servo telemetry
- MCU command panel
- log viewer
- pipeline stepper

Must include buttons:

- PICK
- RELEASE
- HOME
- CALIBRATE
- E-STOP
- RESUME

## 4. Deployments
Purpose: release control.

Show:

- current prod version
- canary version
- gate metrics
- canary rollout timeline
- rollback button
- pass/fail reasons
- evidence pack link

## 5. Triage Center
Purpose: RCA workflow.

Show:

- incidents list
- severity filter
- category filter: MECH/MODEL/THERMAL/NET/MCU/CAMERA
- root cause suggestions
- bundle generation button
- frame/log/telemetry evidence

## 6. Models
Purpose: AI model operations.

Show:

- Mask R-CNN card
- GQ-CNN card
- InternImage card
- model version table
- dataset version
- metrics trend
- drift PSI
- edge export status: ONNX/TensorRT/INT8

## 7. Telemetry Explorer
Purpose: query robot metrics.

Show:

- robot multiselect
- metric multiselect
- date range picker
- anomaly markers
- deployment markers
- CSV export

## 8. Artifact Explorer
Purpose: inspect evidence.

Show:

- failed frames
- masks
- depth maps
- grasp candidates
- JSON metadata
- PCD sample links
- similar sample search

## 9. Settings
Purpose: operational configuration.

Settings:

- gate thresholds
- alert thresholds
- API base URL
- WebSocket URL
- overlay defaults
- MCU config
- command timeout
- auth settings

## Visual Design

Style:

- dark ops console
- 12-column grid
- green PASS glow
- red FAIL pulse
- yellow CANARY/WARN
- mono font for hashes/logs
- compact industrial layout

## Global Behaviors

### cursorTime Sync

- chart hover sets cursorTime
- log click sets cursorTime
- frame viewer jumps to cursorTime
- pipeline stepper highlights matching phase

### Health Drawer

Accessible from topbar.

Show:

- backend
- PostgreSQL
- Redis
- edge-agent
- MCU
- camera
- Kubernetes pod state
- ingest lag
- last 50 errors

### Error UX

Every panel must show:

- loading state
- empty state
- error state
- retry button
- request ID if available
