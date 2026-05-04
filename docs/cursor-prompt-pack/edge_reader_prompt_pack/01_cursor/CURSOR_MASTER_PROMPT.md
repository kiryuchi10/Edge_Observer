# Cursor Master Prompt

You are a senior fullstack robotics delivery engineer. Work inside the existing Edge Reader repository extracted from the ZIP. Do not delete existing working files. Add production-ready modules incrementally.

## Mission
Upgrade Edge Reader into a fullstack edge hardware/software integration platform:
- React frontend dashboard
- FastAPI backend
- Edge Agent on Raspberry Pi/Jetson/Ubuntu
- Arduino/ESP32 MCU integration
- OpenCV measurement pipeline
- Blender/CAD command export
- MCP-style tool interface
- PostgreSQL database
- Docker/Ubuntu/CI/CD/test/deployment support

## Branching
Run:
```bash
git checkout -b feature/edge-reader-fullstack-hardware-mcp
```

## Non-negotiable rules
1. Keep all existing routes working.
2. Add tests with every new API/service.
3. Use `.env.example`; never hardcode secrets.
4. Use safe hardware abstraction. Do not implement dangerous X-ray generation or high-voltage instructions.
5. Use mock adapters first, then serial/MQTT/GPIO adapters.
6. Add README/SOP for each major module.
7. Prefer typed contracts: Pydantic backend, TypeScript frontend.

## Output expected from Cursor
Create or update:
```text
apps/backend-api/app/
  main.py
  api/v1/routes_devices.py
  api/v1/routes_telemetry.py
  api/v1/routes_commands.py
  api/v1/routes_measurements.py
  api/v1/routes_cad.py
  api/v1/routes_validation.py
  core/config.py
  db/session.py
  db/models.py
  db/migrations/
  schemas/
  repositories/
  services/
  tests/

apps/edge-agent/app/
  api/routes_capture.py
  api/routes_geometry.py
  api/routes_devices.py
  api/routes_commands.py
  adapters/base.py
  adapters/mock_adapter.py
  adapters/serial_adapter.py
  adapters/mqtt_adapter.py
  adapters/gpio_adapter.py
  services/vision_measurement.py
  services/cad_generator.py
  services/telemetry_client.py
  services/safety.py
  runtime/watchdog.py

frontend/src/
  api/client.ts
  types/api.ts
  pages/FleetOverview.tsx
  pages/LiveCapture.tsx
  pages/MeasurementWorkbench.tsx
  pages/CadExport.tsx
  pages/DeviceRegistry.tsx
  pages/TelemetryConsole.tsx
  pages/ValidationCenter.tsx
  components/

mcp/
  server.py
  tools/
  README.md

infra/
  docker/
  compose/
  github-actions/
  scripts/

docs/
  SOP_EDGE_READER_FULLSTACK.md
  HARDWARE_DEPLOYMENT_RPI_ARDUINO.md
  VALIDATION_MATRIX.md
```

## First implementation task
Start by adding database models, schemas, and API route skeletons. Then connect the frontend to those APIs with mock fallback.
