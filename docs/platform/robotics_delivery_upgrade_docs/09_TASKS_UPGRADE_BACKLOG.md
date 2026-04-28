# 09. Upgrade Backlog

## P0 — Hardware and Safety

- [ ] [BE] Add `/api/control/command` with command schema validation.
- [ ] [BE] Store all control commands in `control_commands` table.
- [ ] [BE] Publish commands to Redis pub/sub or MQTT.
- [ ] [EDGE] Implement edge-agent command listener.
- [ ] [EDGE] Implement serial bridge to ESP32/Arduino.
- [ ] [MCU] Implement ACK/NACK protocol.
- [ ] [MCU] Implement servo angle clamp.
- [ ] [MCU] Implement watchdog timeout.
- [ ] [MCU] Implement current monitoring.
- [ ] [FE] Add E-STOP confirmation flow.
- [ ] [FE] Add MCU ACK panel.
- [ ] [QA] Test E-STOP latency.
- [ ] [QA] Test no-ACK degraded state.

## P0 — Release Gate and Rollback

- [ ] [BE] Persist release gate evaluations.
- [ ] [BE] Add gate evidence pack generator.
- [ ] [BE] Add rollback API endpoint.
- [ ] [FE] Add ReleaseGatePanel with pass/fail reasons.
- [ ] [FE] Add rollback history table.
- [ ] [INFRA] Add ArgoCD rollback script.
- [ ] [QA] Add gate failure tests.

## P1 — AI Model Operations

- [ ] [BE] Add model registry table.
- [ ] [BE] Add model registry API.
- [ ] [FE] Add ModelLineageCard.
- [ ] [FE] Add Mask R-CNN model card.
- [ ] [FE] Add GQ-CNN model card.
- [ ] [FE] Add InternImage model card.
- [ ] [ML] Add ONNX export script.
- [ ] [ML] Add TensorRT conversion notes.
- [ ] [ML] Add drift PSI batch job.

## P1 — Triage

- [ ] [BE] Add triage bundle API.
- [ ] [BE] Collect camera frames.
- [ ] [BE] Collect servo telemetry.
- [ ] [BE] Collect edge-agent logs.
- [ ] [BE] Collect Docker logs.
- [ ] [BE] Collect Kubernetes pod logs.
- [ ] [FE] Add incident detail panel.
- [ ] [FE] Add RCA suggestion card.
- [ ] [QA] Add failure injection tests.

## P1 — Dashboard

- [ ] [FE] Add HealthDrawer.
- [ ] [FE] Add DatasetExplorerDrawer.
- [ ] [FE] Add ArtifactExplorer.
- [ ] [FE] Add RobotDetail page.
- [ ] [FE] Add LiveCameraPanel overlay toggles.
- [ ] [FE] Add cursorTime synchronization.
- [ ] [FE] Add requestId display on errors.

## P2 — Portfolio and Demo

- [ ] [DOCS] Add project story README.
- [ ] [DOCS] Add architecture diagram.
- [ ] [DOCS] Add demo script.
- [ ] [DOCS] Add interview summary.
- [ ] [FE] Add Delivery Evidence page.
- [ ] [FE] Add guided demo mode.
- [ ] [QA] Record demo validation checklist.
