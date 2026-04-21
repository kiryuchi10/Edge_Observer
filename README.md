# Edge Observer (Repositioned from Edge Reader)

Edge-first experimental vision and auto-documentation platform for Raspberry Pi + optional MCU trigger nodes.

`edge_reader` is now positioned as an integration base that combines:

- `visionMapper` style ROI/calibration/coordinate logic
- edge runtime for ingestion, event logging, OCR triggers, and report generation

## Core Direction

- edge-first, event-driven runtime
- lightweight ROI-based analysis by default
- offline-capable local operation
- optional backend sync for heavy analytics or RAG

## Proposed Structure

- `docs/`: architecture, contracts, roadmap, deployment
- `apps/edge-agent`: on-device runtime for Pi
- `apps/backend-api`: optional centralized processing/sync
- `packages/vision-mapper`: reusable ROI/calibration utilities
- `packages/event-engine`: trigger and event logic
- `packages/doc-generator`: Markdown/JSON report generation
- `packages/shared-types`: shared contracts and schemas

## Documentation First

See the docs package for the integration plan:

- `docs/project-charter.md`
- `docs/integration-strategy.md`
- `docs/repo-merge-plan.md`
- `docs/requirements.md`
- `docs/design.md`
- `docs/tasks.md`

## Implementation Principles

- thin API routes, logic in services/pipelines
- append-only raw event records
- explicit schemas/contracts for all endpoints
- queue-based deferred sync for unstable networks

## Status

Current milestone: docs and repository restructuring baseline for Edge Observer MVP.
