# Testing Prompt

Add test coverage for Edge Reader.

## Backend tests
Use pytest:
- health route
- device CRUD
- telemetry ingestion/query
- command create/status
- calibration create/list
- measurement job create/read
- CAD job generation
- validation gate logic
- audit log creation

## Edge-agent tests
- mock adapter command execution
- serial adapter parse logic without real port
- safety clamp
- measurement from points
- Blender command generation

## Frontend tests
- API client mock mode
- page render smoke tests
- PASS/FAIL validation UI state

## Hardware-in-loop simulation
Create `tests/hil/test_mock_hardware_loop.py`:
1. Register mock ESP32.
2. Send servo command.
3. Receive ack.
4. Post telemetry.
5. Run validation gate.

## Reports
Generate `validation_report.md` with:
- date
- commit hash
- environment
- devices tested
- KPI results
- pass/fail
- next action
