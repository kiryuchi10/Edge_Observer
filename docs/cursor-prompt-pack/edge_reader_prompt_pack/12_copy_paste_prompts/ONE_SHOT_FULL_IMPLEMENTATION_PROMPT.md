# One-shot Full Implementation Prompt

Upgrade this repository into a complete Edge Reader Fullstack Hardware Integration Platform.

Implement:
- React + TypeScript dashboard pages for live capture, OpenCV measurement, CAD export, device registry, command console, telemetry, validation gates, and docs.
- FastAPI backend with SQLAlchemy/PostgreSQL models for devices, telemetry, commands, measurements, CAD jobs, validation runs, and generated spec documents.
- Edge Agent routes for capture, calibration, measurement, CAD command generation, command execution, and telemetry upload.
- Hardware adapters for mock, serial Arduino/ESP32, HTTP, MQTT, and Raspberry Pi GPIO.
- MCP-style tool server exposing capture_frame, measure_image, generate_blender_commands, register_device, send_command, ingest_telemetry, create_validation_report.
- Docker Compose for backend, frontend, edge-agent, postgres, redis, mqtt broker.
- Ubuntu/Raspberry Pi setup scripts.
- GitHub Actions CI/CD with lint, tests, build, Docker image build, and release artifact packaging.
- Validation matrix and SOP docs.

Constraints:
- Preserve existing app behavior.
- Do not implement unsafe DIY X-ray/high-voltage/radiation generation.
- For hidden geometry, use CAD inference, multi-view/depth scan, or certified CT import only.
- Add tests for every service and route.
- Use `.env.example` and typed contracts.

Return:
1. File tree.
2. Implementation code.
3. Commands to run locally.
4. Commands to deploy to Raspberry Pi/Ubuntu.
5. Testing and validation checklist.
