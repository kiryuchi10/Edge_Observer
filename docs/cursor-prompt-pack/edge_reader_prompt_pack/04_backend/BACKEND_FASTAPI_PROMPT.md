# Backend FastAPI Prompt

Implement production-ready FastAPI backend for Edge Reader.

## Required structure
```text
apps/backend-api/app/
  main.py
  core/config.py
  db/session.py
  db/models.py
  schemas/
  repositories/
  services/
  api/v1/
  tests/
```

## Database models
Implement SQLAlchemy models:
- `Device`: id, name, type, connection_uri, status, capabilities, metadata_json, created_at, updated_at
- `TelemetryEvent`: id, device_id, metric_name, metric_value, unit, payload_json, created_at
- `Command`: id, target_device_id, command_type, payload_json, status, ack_payload_json, error_message, created_at, completed_at
- `MeasurementJob`: id, source_type, image_path, calibration_id, result_json, confidence, status, created_at
- `CalibrationProfile`: id, name, pixels_per_mm, camera_matrix_json, distortion_json, created_at
- `CadJob`: id, measurement_job_id, shape_type, parameters_json, blender_script, export_path, status, created_at
- `ValidationRun`: id, run_type, kpi_json, pass_fail, report_path, created_at
- `SpecDocument`: id, title, document_type, source_job_id, markdown_body, created_at

## API endpoints
Prefix `/api/v1`:
- `GET /health`
- `POST /devices`, `GET /devices`, `GET /devices/{id}`, `PATCH /devices/{id}`
- `POST /telemetry`, `GET /telemetry`
- `POST /commands`, `GET /commands/{id}`
- `POST /measurements`, `GET /measurements/{id}`
- `POST /calibrations`, `GET /calibrations`
- `POST /cad/jobs`, `GET /cad/jobs/{id}`
- `POST /validation/runs`, `GET /validation/runs/{id}`
- `POST /spec-documents`, `GET /spec-documents/{id}`

## Services
- DeviceRegistryService
- TelemetryService
- CommandService
- MeasurementService
- CadService
- ValidationGateService
- SpecDocumentService

## Validation gates
Implement default gate logic:
- dimension_error_mm <= 1.0
- edge_latency_ms <= 150
- command_ack_rate >= 0.98
- telemetry_loss_rate <= 0.02
- safety_clamp_violations == 0

## Tests
Use pytest + TestClient. Add tests for every route with SQLite test DB.
