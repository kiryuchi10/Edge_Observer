# Design

## Architecture Overview
The platform is organized into layered modules:

1. `packages/vision-mapper` (spatial understanding)
2. `packages/event-engine` (trigger/evaluation logic)
3. `apps/edge-agent` (runtime orchestration on Raspberry Pi)
4. `packages/doc-generator` (Markdown/JSON output)
5. `apps/backend-api` (optional heavy processing and sync endpoints)

## Separation of Concerns
- API routes: transport only
- Services: business logic
- Pipelines: frame/event/OCR orchestration
- Storage: repositories and schemas
- UI/dashboard (future): orchestration only, not logic

## Edge Runtime Flow
1. create session
2. acquire frames at configured sampling rate
3. normalize/calibrate frame using vision-mapper
4. evaluate event rules on ROIs
5. conditionally run OCR/CV on selected regions
6. persist event + snapshot
7. update report fragments
8. enqueue sync item if configured

## Storage Strategy
- Edge node source of truth: SQLite
- optional backend: PostgreSQL
- snapshots as files + metadata rows
- sync queue with retry count and status

## Design Tradeoffs
- event-driven ROI pipeline improves performance, may miss unsignaled anomalies
- local-first persistence improves reliability, adds sync consistency concerns
- modular packages improve maintainability, requires interface discipline
