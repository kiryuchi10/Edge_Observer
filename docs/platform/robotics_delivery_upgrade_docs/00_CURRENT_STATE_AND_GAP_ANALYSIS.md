# 00. Current State and Gap Analysis

## Project Context
This project is an Autonomous Picking Robot + Learning Control Delivery Platform inspired by Brightpick/Avride-style industrial robotics operations. The implemented baseline includes:

- React/Vite/TypeScript operations dashboard
- FastAPI backend
- PostgreSQL/TimescaleDB telemetry storage
- Redis caching/pub-sub
- pgvector for artifact and grasp similarity search
- Docker Compose local stack
- Kubernetes/Helm/Kustomize/ArgoCD production strategy
- GitHub Actions CI/CD
- Release gate logic
- Triage center and incident workflow
- Edge-agent concept for Raspberry Pi / Jetson / MCU integration

## Current Strengths

### Frontend
- Fleet Overview, Live Run, Deployments, Triage, Models, Telemetry, Artifacts, Settings pages exist conceptually.
- Dashboard uses industrial dark-console layout.
- KPI concepts include grasp success, latency p95, servo jitter, camera FPS, drop rate, IoU, drift.
- Cursor-time synchronization concept exists across charts, logs, and frames.

### Backend
- FastAPI service separation is already planned.
- API groups include telemetry, fleet, robots, incidents, models, artifacts, control, settings.
- Redis cache strategy exists for latest robot state.
- TimescaleDB is selected for high-rate telemetry.
- pgvector is selected for similarity search.

### DevOps
- Docker, Helm, Kustomize, ArgoCD, GitHub Actions and rollback strategy are planned.
- Versioning concepts include model hash, config hash, edge version, git commit.
- Staging/prod overlays are planned.

## Major Remaining Gaps

### 1. Hardware Integration Gap
The dashboard and backend are advanced, but physical robot integration needs stronger validation:

- MCU command ACK loop
- Servo angle clamp
- Current monitoring
- Watchdog timeout
- Emergency stop propagation
- Network reconnect behavior
- Hardware-in-the-loop validation

### 2. AI Model Traceability Gap
The project must show model lineage:

- Dataset version
- Label schema version
- Model architecture
- Training config
- Evaluation metrics
- Deployment target
- Model hash
- Rollback model

### 3. Test/Validation Gap
Need a formal validation plan:

- Unit tests
- API integration tests
- Frontend tests
- Edge-agent tests
- MCU firmware tests
- HIL tests
- Release-gate tests
- Failure injection tests

### 4. Operational Evidence Gap
For interview and portfolio use, the platform needs evidence packs:

- Gate decision evidence
- Logs around failure
- Frame snapshot
- Servo current history
- Latency timeline
- Model version
- Config version
- RCA conclusion

## Delivery Engineer Positioning
This project should be framed not only as an ML perception project, but as a real-world delivery platform:

- Perception is one subsystem.
- Control safety is mandatory.
- Telemetry proves reliability.
- Release gates prevent bad deployments.
- Rollback reduces field risk.
- Triage shortens MTTR.
- Fleet dashboard turns robots into an operable system.
