# Implementation Order

## Phase 1 - Stabilize repo
- Create branch `feature/edge-reader-integration-platform`.
- Add `.env.example` for backend, frontend, edge-agent, database, MQTT.
- Normalize API prefix to `/api/v1` for cloud backend and `/v1` for edge-agent.
- Add shared TypeScript/Pydantic contract docs.

## Phase 2 - Database and API
- Implement SQLAlchemy models for devices, telemetry, commands, measurements, CAD jobs, validation runs, and spec documents.
- Add Alembic migrations.
- Add CRUD repositories and service layer.
- Add API routes and OpenAPI docs.

## Phase 3 - Edge Agent and hardware adapters
- Implement adapter interface: mock, serial, HTTP, MQTT, GPIO.
- Add Raspberry Pi/Jetson setup scripts.
- Add ESP32/Arduino firmware template.
- Add watchdog, safety clamp, command acknowledgement, telemetry upload.

## Phase 4 - Frontend dashboard
- Add pages: Fleet Overview, Live Capture, Measurement, CAD Export, Devices, Commands, Telemetry, Validation, Docs.
- Connect to backend and edge-agent APIs.
- Add mock fallback mode.

## Phase 5 - MCP integration layer
- Add tool registry exposing app capabilities as callable tools.
- Implement tools for capture frame, measure image, generate CAD commands, register device, send command, read telemetry, create validation bundle.

## Phase 6 - Docker/Ubuntu/CI/CD
- Add Dockerfiles for frontend, backend, edge-agent.
- Add docker-compose with Postgres, Redis/MQTT optional.
- Add GitHub Actions: lint, test, build, docker build, release artifacts.
- Add Ubuntu/Raspberry Pi setup scripts.

## Phase 7 - Testing and validation
- Unit tests for services.
- Integration tests for API.
- Hardware-in-loop mock tests.
- Validation matrix for dimension accuracy, latency, command safety, telemetry durability.
