# 10. Command-Only Setup Scripts

## Which CLI Should Be Used?

## Windows
Use PowerShell 7 for:

- installing WSL2
- installing Docker Desktop
- installing Git
- installing VS Code

Use WSL Ubuntu bash for:

- Docker Compose
- Python venv
- Node/npm
- Kubernetes CLI
- Helm/Kustomize/ArgoCD
- running project scripts

## macOS / Linux
Use bash or zsh.

## Python Environment
Recommended:

- use `venv` for backend app
- use Conda only when ML/CUDA/TensorFlow/PyTorch dependency isolation is needed

## Setup Commands — Ubuntu / WSL

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl wget unzip build-essential python3 python3-venv python3-pip
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
node -v
npm -v
python3 --version
```

## Docker Install — Ubuntu

```bash
sudo apt install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
```

## Project Folder Creation

```bash
mkdir -p brightpick-ops/{backend,frontend,edge,firmware,docs,scripts,k8s,helm}
cd brightpick-ops
mkdir -p backend/app/{api,models,schemas,services,db,tests}
mkdir -p frontend/src/{api,components,pages,store,types,hooks,styles}
mkdir -p edge/systemd
mkdir -p firmware/esp32/src firmware/esp32/include
mkdir -p scripts/setup
```

## Backend Virtual Environment

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn sqlalchemy asyncpg psycopg2-binary redis pydantic alembic pytest pytest-asyncio httpx python-dotenv
pip freeze > requirements.txt
```

## Frontend Setup

```bash
cd ../frontend
npm create vite@latest . -- --template react-ts
npm install
npm install @tanstack/react-query zustand react-router-dom recharts axios lucide-react
npm install -D vitest @testing-library/react @testing-library/jest-dom @testing-library/user-event playwright
```

## Environment Files

```bash
cat > backend/.env <<'ENV'
APP_ENV=dev
AUTH_DISABLED=true
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/brightpick
REDIS_URL=redis://localhost:6379/0
CORS_ORIGINS=http://localhost:5173
MODEL_REGISTRY_PATH=/models
ENV

cat > frontend/.env <<'ENV'
VITE_API_BASE_URL=http://localhost:8000/api
VITE_WS_URL=ws://localhost:8000/ws
VITE_ENV=dev
VITE_APP_VERSION=0.1.0
ENV
```

## Docker Compose Starter

```bash
cat > docker-compose.yml <<'YAML'
services:
  postgres:
    image: timescale/timescaledb:latest-pg15
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: brightpick
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  backend:
    build: ./backend
    env_file:
      - ./backend/.env
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis

  frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    depends_on:
      - backend

volumes:
  postgres_data:
YAML
```

## Run Local Stack

```bash
docker compose up --build
```

## Kubernetes CLI Tools

```bash
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
curl -s https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/hack/install_kustomize.sh | bash
sudo mv kustomize /usr/local/bin/
```

## Useful Makefile Commands

```bash
cat > Makefile <<'MAKE'
.PHONY: dev test test-backend test-frontend build up down logs migrate

dev:
	docker compose up --build

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

test-backend:
	cd backend && source .venv/bin/activate && pytest

test-frontend:
	cd frontend && npm test

test: test-backend test-frontend

build:
	docker compose build

migrate:
	cd backend && source .venv/bin/activate && alembic upgrade head
MAKE
```

## Git Versioning Commands

```bash
git init
git checkout -b develop
git add .
git commit -m "init brightpick robotics ops platform"
git checkout -b feature/dashboard-health-drawer
git checkout develop
git checkout -b feature/edge-agent-command-loop
git checkout develop
git checkout -b feature/mcu-firmware-ack
```
