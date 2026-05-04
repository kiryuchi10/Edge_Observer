# Edge Reader Testing and Validation Matrix

| Area | Test | Acceptance Criteria |
|---|---|---|
| Backend health | GET /api/v1/health | 200 OK |
| Edge health | GET /v1/health | 200 OK |
| Device registry | Register mock/RPi/ESP32/camera | Device persisted with UUID |
| Telemetry ingestion | Post 100 telemetry events | No loss, query returns latest events |
| Command bridge | Send mock servo command | ACK within 500 ms local mock |
| Safety clamp | Command beyond angle/current limit | Rejected or clamped with audit log |
| Image calibration | pixels_per_mm calibration | Stored and reusable |
| OpenCV measurement | Known object image | Dimension error <= 1 mm initial target |
| CAD command generation | Measurement to Blender script | Script generated and syntactically valid |
| Validation gates | KPI JSON pass/fail | Correct pass/fail output |
| Docker | docker compose up --build | All services healthy |
| Frontend | npm build | Build succeeds |
| Hardware mock | Edge-agent mock adapter | No physical hardware required |
| Raspberry Pi | Edge agent service starts | systemd active and health OK |
| ESP32/Arduino | Serial command round trip | ACK returned with telemetry |

## Validation levels
- L0: Unit tests only.
- L1: Docker local integration.
- L2: Hardware mock + webcam.
- L3: Raspberry Pi + USB webcam.
- L4: Raspberry Pi/Jetson + ESP32/Arduino + camera.
- L5: Field pilot with validation report and rollback plan.
