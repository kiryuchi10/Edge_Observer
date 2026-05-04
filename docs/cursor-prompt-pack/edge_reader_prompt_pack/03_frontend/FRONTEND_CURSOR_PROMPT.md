# Frontend Cursor Prompt

Implement the Edge Reader dashboard using React + Vite + TypeScript + Tailwind.

## Pages
- `/fleet` Fleet Overview: device count, online/offline, edge-agent health, latest validation result.
- `/capture` Live Capture: camera feed placeholder, frame capture button, calibration status.
- `/measure` Measurement Workbench: upload/capture image, select calibration, click points, show dimensions, OpenCV result overlay.
- `/cad` CAD Export: generate Blender Python commands, OBJ/PLY/GLB export job status, hidden-line dashed preview based on inferred CAD geometry.
- `/devices` Device Registry: register Raspberry Pi, Jetson, ESP32, Arduino, webcam, depth camera, thermal camera, NIR camera, ultrasonic module.
- `/commands` Command Console: send safe commands to edge-agent/MCU, show ack/fail/timeout.
- `/telemetry` Telemetry Console: charts for latency, servo jitter, current, CPU temp, frame rate, measurement confidence.
- `/validation` Validation Center: KPI gates for dimension error, latency, command ack rate, telemetry loss, safety clamp pass/fail.
- `/docs` SOP viewer.

## Components
Create reusable components:
- `KpiCard`
- `StatusBadge`
- `DeviceTable`
- `TelemetryChart`
- `CommandPanel`
- `ImageMeasurementCanvas`
- `CadCommandViewer`
- `ValidationGateCard`
- `ApiModeBanner`

## API client
Create `src/api/client.ts` with:
- base URL from `VITE_API_BASE_URL`
- edge URL from `VITE_EDGE_AGENT_URL`
- mock fallback controlled by `VITE_USE_MOCKS`
- typed methods for devices, telemetry, commands, measurements, cad, validation

## Type contracts
Create `src/types/api.ts` for:
- Device
- TelemetryEvent
- CommandRequest/Response
- MeasurementJob
- CadJob
- ValidationRun

## UX requirements
- Industrial dashboard style: dark console, 12-grid layout, status badges.
- Clear PASS/FAIL gates.
- No fake X-ray claim. Hidden geometry preview must be labeled `CAD-inferred hidden lines`.
- Add loading/error/empty states.
