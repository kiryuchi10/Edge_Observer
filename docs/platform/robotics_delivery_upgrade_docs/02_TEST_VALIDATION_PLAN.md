# 02. Test and Validation Plan

## Validation Philosophy
This robotics project must validate the complete chain:

```text
Image -> Segmentation -> Grasp -> Action -> MCU -> Servo -> Telemetry -> Gate -> Rollback
```

Testing only the ML model is not enough. Field delivery requires hardware, software, network, and operational validation.

## Test Levels

## 1. Unit Tests

### Backend
Test functions:

- compute_iou()
- compute_drift_psi()
- evaluate_release_gate()
- classify_root_cause()
- command_payload_validator()
- servo_angle_clamp()
- jitter_rms()

### Frontend
Test components:

- KpiCard
- StatusBadge
- DriftGauge
- LogViewer
- ControlPanel
- LiveCameraPanel
- PickPipelineStepper
- ReleaseGatePanel

### MCU Firmware
Test logic:

- angle clamp
- force clamp
- watchdog timeout
- invalid command reject
- ACK response format

## 2. API Integration Tests

Required endpoints:

```text
GET  /api/health
GET  /api/fleet/summary
GET  /api/robots/{robotId}
GET  /api/robots/{robotId}/telemetry
POST /api/telemetry/ingest
POST /api/control/command
GET  /api/control/status/{robotId}
POST /api/release/evaluate
POST /api/deploy/rollback
POST /api/triage/bundle
```

Validation:

- Request schema validation
- Response schema validation
- Error envelope consistency
- Request ID propagation
- Auth check
- Rate limit check

## 3. Hardware-in-the-Loop Tests

### HIL Setup

```text
Laptop / Dev PC
  -> WiFi / Ethernet
  -> Raspberry Pi or Jetson
  -> USB Serial / UART / WebSocket
  -> ESP32 or Arduino
  -> Servo motor + optional current sensor
```

### Test Cases

| Test | Expected Result |
|---|---|
| Send HOME | Servo returns to safe home angle |
| Send PICK | Gripper closes within force limit |
| Send E_STOP | Command interrupts all active motion |
| Disconnect WiFi | Edge enters safe local mode |
| MCU no ACK | Backend marks robot degraded |
| Servo jitter spike | Gate fails if threshold exceeded |
| High latency | Release gate blocks promotion |

## 4. Failure Injection Tests

Inject failures:

- Camera unplug
- Bad lighting
- Blurry frame
- GPU throttling
- Redis unavailable
- PostgreSQL unavailable
- MCU serial disconnect
- Servo current spike
- Packet loss
- Bad model hash

Expected behavior:

- Error visible in dashboard
- Incident created
- Triage bundle generated
- Release gate fails if KPI threshold breached
- System avoids unsafe command execution

## 5. Release Gate Validation

Gate conditions:

```python
FAIL if:
    grasp_success_rate < 0.93
    or pickup_rate < 0.90
    or segmentation_iou < 0.85
    or latency_p95_ms > 150
    or servo_jitter_rms > threshold
    or drift_psi > 0.20
    or camera_drop_rate > threshold
    or thermal_throttled is True
```

Gate must store:

- metric values
- threshold values
- pass/fail reason
- model hash
- config hash
- git commit
- deployment environment
- robot cohort

## 6. Acceptance Criteria

The platform is acceptable when:

- Dashboard updates without mock data.
- Robot command receives MCU ACK.
- E-STOP works within target latency.
- Telemetry ingestion works continuously for 1 hour.
- Release gate blocks bad canary.
- Rollback restores previous version.
- Triage bundle contains logs, metrics, and frames.
- Test suite passes in CI.
