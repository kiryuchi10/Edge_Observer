# Database Schema Prompt

Design and implement Edge Reader database support.

## Local/prod mode
- Local edge mode: SQLite allowed.
- Production mode: PostgreSQL required.
- Use SQLAlchemy ORM and Alembic migrations.

## Tables
1. `devices`
2. `telemetry_events`
3. `commands`
4. `calibration_profiles`
5. `measurement_jobs`
6. `cad_jobs`
7. `validation_runs`
8. `spec_documents`
9. `audit_logs`

## Important indexes
- telemetry_events: `(device_id, created_at)`
- commands: `(target_device_id, status, created_at)`
- measurement_jobs: `(status, created_at)`
- validation_runs: `(pass_fail, created_at)`
- audit_logs: `(entity_type, entity_id, created_at)`

## Migration tasks
- Add Alembic config.
- Add first migration file.
- Add seed script with mock devices:
  - Raspberry Pi Edge Node
  - ESP32 Servo Controller
  - USB Webcam
  - Intel RealSense Depth Camera
  - Mock Thermal Sensor

## Data retention
- Telemetry raw: 30 days local, 180 days cloud.
- Validation reports/spec docs: retain indefinitely.
- Commands: retain 1 year.

## API persistence rule
Every command and validation action must create an audit log.
