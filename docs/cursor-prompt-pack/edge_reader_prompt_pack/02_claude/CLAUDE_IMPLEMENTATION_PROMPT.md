# Claude Implementation Prompt

You are Claude acting as a senior software architect and robotics integration engineer. Generate complete implementation files for the Edge Reader project.

## Context
The project has an existing FastAPI backend, edge-agent, React dashboard, and Docker Compose. It needs to become a hardware-integrated fullstack platform for webcam/depth-camera capture, OpenCV measurement, CAD/Blender command generation, MCU command dispatch, telemetry ingestion, validation, and deployment.

## Generate code with these qualities
- Production-oriented but understandable.
- Clear directory structure.
- Comments only where they explain non-obvious logic.
- Typed APIs and DTOs.
- Separation between route, service, repository, schema, model.
- Mock-first hardware adapters.
- Safe design: no DIY X-ray/high-voltage instructions.

## Deliverables
Return file tree first, then full code file-by-file for:
1. Backend API routes and database models.
2. Edge-agent adapters and OpenCV measurement services.
3. React frontend pages/components.
4. MCP-style tool server.
5. Docker Compose, Dockerfiles, Ubuntu setup scripts.
6. GitHub Actions workflow.
7. Test files and validation matrix.
8. Hardware deployment SOP for Raspberry Pi + Arduino/ESP32.

## Architecture
Use this pipeline:
```text
Camera / Depth Sensor / Thermal / NIR / Ultrasonic
        ↓
Edge Agent: capture + calibration + measurement + safety
        ↓
Backend API: registry + telemetry + command orchestration + database
        ↓
Frontend Dashboard: live view + measurement + CAD export + validation
        ↓
MCP Tool Layer: callable tools for automation and AI assistants
        ↓
Hardware MCU: ESP32/Arduino executes safe commands and returns telemetry
```

## Important safety rule
For X-ray/CT: implement only import/export/data-management functionality for certified scan data. Do not provide instructions to build X-ray hardware.
