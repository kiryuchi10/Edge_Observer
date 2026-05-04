# Project Context: Edge Reader Integrated Platform

You are working on an Edge Reader project that already contains:
- FastAPI backend under `apps/backend` and `apps/backend-api`
- Edge Agent under `apps/edge-agent`
- React dashboard under `frontend/src/pages/EdgeReaderDashboard.js`
- Docker Compose and Dockerfiles
- Docs for edge hardware/software integration, safe scanning alternatives, CAD measurement SOP, and X-ray/CT alternatives

## Goal
Build a production-ready fullstack platform that can:
1. Capture frames from webcam/depth camera.
2. Measure object dimensions using OpenCV calibration.
3. Generate simple geometry instructions and Blender command scripts.
4. Register hardware devices and MCU endpoints.
5. Send commands to MCU/Arduino/ESP32/Raspberry Pi hardware adapters.
6. Ingest telemetry from software and hardware.
7. Store measurements, devices, commands, telemetry, validation runs, and generated specs in a database.
8. Expose a React dashboard for live operation, measurement, CAD export, device registry, telemetry, and validation gates.
9. Support Docker, Ubuntu, Raspberry Pi, and CI/CD deployment.

## Safety Boundary
Do not implement DIY X-ray source construction, radiation generation, or unsafe high-voltage procedures. The app can import files from certified X-ray/CT services, but should focus on safe sensors: webcam, depth camera, structured light, NIR camera, thermal camera, ultrasonic module, and LiDAR.

## Preferred stack
- Frontend: React + Vite + TypeScript + Tailwind + Recharts
- Backend: FastAPI + Pydantic + SQLAlchemy + Alembic
- Edge Agent: FastAPI + OpenCV + Open3D optional + pyserial + gpiozero optional
- Database: PostgreSQL for production, SQLite for local edge mode
- Messaging: MQTT optional, HTTP/WebSocket required
- CI/CD: GitHub Actions
- Containerization: Docker Compose local, Kubernetes optional for production
- Hardware: Raspberry Pi 5 / Jetson Nano or Orin Nano, ESP32 or Arduino for servo/sensor control
