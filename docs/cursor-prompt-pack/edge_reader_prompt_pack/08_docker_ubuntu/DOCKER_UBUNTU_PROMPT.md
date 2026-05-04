# Docker + Ubuntu Setup Prompt

Implement Docker and Ubuntu setup for Edge Reader.

## Docker Compose services
- `postgres`
- `redis`
- `mqtt` using eclipse-mosquitto
- `backend-api`
- `edge-agent`
- `frontend`

## Dockerfiles
- Backend: Python slim, install FastAPI deps, run uvicorn.
- Edge Agent: Python slim or Ubuntu base with OpenCV libs, pyserial, optional gpio extras.
- Frontend: Node build stage + nginx serve stage.

## Env files
Create `.env.example`:
```env
APP_ENV=local
DATABASE_URL=postgresql+psycopg://edge:edge@postgres:5432/edge_reader
REDIS_URL=redis://redis:6379/0
MQTT_URL=mqtt://mqtt:1883
BACKEND_API_PORT=8000
EDGE_AGENT_PORT=8020
FRONTEND_PORT=5173
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_EDGE_AGENT_URL=http://localhost:8020/v1
```

## Ubuntu setup scripts
Create:
```text
infra/scripts/setup_ubuntu_server.sh
infra/scripts/setup_raspberry_pi_edge.sh
infra/scripts/install_docker_compose.sh
infra/scripts/run_local_stack.sh
```

## Commands to document
```bash
cp .env.example .env
docker compose up --build
curl http://localhost:8000/api/v1/health
curl http://localhost:8020/v1/health
```
