# Integration Strategy

## Objective
Use `edge_reader` as the runtime integration base and absorb `visionMapper` as a reusable package for ROI/calibration logic.

## Role Split
### Vision Mapper Domain
- ROI definition and versioning
- camera calibration and perspective transforms
- coordinate mapping utilities

### Edge Reader Domain
- camera ingestion and frame sampling
- event detection and trigger logic
- OCR orchestration
- local storage + snapshot persistence
- report generation + optional backend sync

## Integration Principles
- keep package boundaries explicit (no flat merge)
- routes stay thin, logic stays in services/pipelines
- heavy inference is optional escalation, not default path
- event logs are primary artifact; raw video is secondary

## Runtime Sequence
1. session starts, camera opens
2. frame sampled at low FPS
3. mapping package aligns frame and exposes ROIs
4. event engine evaluates ROI signals/rules
5. on trigger: OCR/CV runs on ROI crop
6. event + snapshot stored locally
7. report fragments updated
8. sync queue uploads when network available

## Tradeoffs
- event-driven design lowers compute but needs careful rule tuning
- strict modularity improves maintainability but adds initial packaging work
- offline-first increases robustness but requires queue/retry observability
