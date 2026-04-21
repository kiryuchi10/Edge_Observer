# Branch Strategy

## Main Branches
- `main`: stable release-ready baseline
- `feat/edge-observer-mvp`: integration umbrella

## Feature Branches
- `feat/visionmapper-integration`
- `feat/roi-event-pipeline`
- `feat/edge-docgen`
- `feat/pi-deployment`
- `feat/backend-sync-api`

## Suggested Order
1. `feat/edge-observer-mvp` (docs + structure)
2. `feat/visionmapper-integration` (ROI/calibration package wiring)
3. `feat/roi-event-pipeline` (trigger and persistence contracts)
4. `feat/edge-docgen` (report automation)
5. `feat/pi-deployment` (runtime hardening)

## PR Rules
- one module boundary per PR
- include schema/contract updates when behavior changes
- include minimal smoke test notes
- no direct business logic in route layers
