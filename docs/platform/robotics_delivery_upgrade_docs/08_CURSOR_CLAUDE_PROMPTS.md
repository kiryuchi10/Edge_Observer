# 08. Cursor and Claude Prompts

## Prompt 1 — Dashboard First, No Mock Data

```text
You are a senior frontend engineer building an industrial robotics fleet operations dashboard similar to Brightpick/Avride/Tesla.

Stack:
- React + Vite + TypeScript
- React Router
- Zustand
- TanStack Query
- Recharts
- Tailwind

Instruction:
Implement dashboard pages first, then backend integration. Do not use mock data. Every component must call real API hooks. If an API is not ready, create the typed API client and show loading/error/empty states, but do not hardcode fake operational data.

Pages:
1. Fleet Overview
2. Robot Detail
3. Live Run
4. Deployments
5. Triage Center
6. Models
7. Telemetry Explorer
8. Artifact Explorer
9. Settings

Required components:
- HealthDrawer
- ControlPanel
- EStopButton
- LiveCameraPanel
- SegmentationOverlay
- GraspVectorOverlay
- DepthHeatmapOverlay
- PickabilityGauge
- GraspCandidateList
- PickPipelineStepper
- LogViewer
- ReleaseGatePanel
- EvidencePackPanel
- DatasetExplorerDrawer
- ModelLineageCard

Global state:
- selectedRobot
- cursorTime
- timeRange
- overlayToggles
- healthDrawerOpen
- sidebarCollapsed

Important behavior:
- chart hover updates cursorTime
- log click updates cursorTime
- Live camera frame uses cursorTime
- E-STOP requires confirmation
- Every API error displays requestId
```

## Prompt 2 — Backend API Implementation

```text
You are a senior backend engineer implementing a FastAPI backend for an autonomous picking robot fleet platform.

Stack:
- FastAPI
- SQLAlchemy async
- PostgreSQL + TimescaleDB
- Redis
- pgvector
- Alembic
- Pytest

Implement real APIs for:
- health
- fleet summary
- robot detail
- telemetry ingest/query
- control command
- MCU ACK status
- release gate evaluation
- deployment rollback
- triage bundle generation
- model registry
- dataset explorer
- artifact explorer
- settings

Do not use mock data. Use database queries, Redis cache, and typed Pydantic schemas.

Add:
- request ID middleware
- error envelope
- auth middleware with AUTH_DISABLED for local dev
- rate limiting on telemetry ingest
- Redis latest-state cache
- TimescaleDB hypertables
- pgvector similarity search
- release gate evidence persistence
```

## Prompt 3 — Edge Agent

```text
You are an edge robotics engineer. Implement an edge-agent that runs on Raspberry Pi or Jetson.

Requirements:
- connect to backend via HTTP/WebSocket/MQTT
- receive control commands
- forward commands to ESP32/Arduino via serial
- enforce local safety checks
- wait for MCU ACK
- upload telemetry to backend
- expose /health endpoint
- reconnect automatically after network loss
- store pending logs locally if offline

Create:
- edge/edge_agent.py
- edge/config.yaml
- edge/systemd/edge-agent.service
- edge/README.md
- tests for command parsing and ACK handling
```

## Prompt 4 — MCU Firmware

```text
You are an embedded robotics control engineer. Implement ESP32 firmware for a 4-6 DOF robot arm.

Requirements:
- parse JSON commands from serial or WebSocket
- support E_STOP, RESUME, HOME, CALIBRATE, PICK, RELEASE, SET_SERVO_ANGLE
- clamp servo angles
- smooth servo motion
- monitor current sensor
- detect jitter
- watchdog timeout
- send ACK/NACK for every command
- publish telemetry

Create PlatformIO project:
firmware/esp32/
- src/main.cpp
- src/command_parser.cpp
- src/servo_controller.cpp
- src/safety.cpp
- src/telemetry.cpp
- src/watchdog.cpp
- include/config.h
- platformio.ini
```

## Prompt 5 — Test and Validation

```text
You are a robotics QA/reliability engineer. Create complete tests for the robotics delivery platform.

Include:
- backend unit tests
- API integration tests
- frontend component tests
- Playwright E2E tests
- edge-agent tests
- MCU protocol tests
- hardware-in-the-loop test checklist
- failure injection tests
- release gate validation tests

Create tests and document how to run:
- make test
- make test-backend
- make test-frontend
- make e2e
- make hil-check
```
