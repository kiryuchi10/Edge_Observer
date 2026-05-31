# 🚀 프로덕션 배포 완전 가이드
## Docker + PostgreSQL + MongoDB + GitHub Actions CI/CD

---

# 파트 1: Docker Compose 설정

## 1-1. docker-compose.yml (완전 스택)

```yaml
version: '3.8'

services:
  # PostgreSQL
  postgres:
    image: postgres:15-alpine
    container_name: neuralrecon-postgres
    environment:
      POSTGRES_USER: neuralrecon_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: neuralrecon_db
      POSTGRES_INITDB_ARGS: "--encoding=UTF8 --locale=C"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./sql/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    networks:
      - neuralrecon_network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U neuralrecon_user"]
      interval: 10s
      timeout: 5s
      retries: 5

  # MongoDB
  mongodb:
    image: mongo:7.0
    container_name: neuralrecon-mongodb
    environment:
      MONGO_INITDB_ROOT_USERNAME: ${MONGO_USERNAME}
      MONGO_INITDB_ROOT_PASSWORD: ${MONGO_PASSWORD}
      MONGO_INITDB_DATABASE: neuralrecon
    volumes:
      - mongodb_data:/data/db
      - ./mongo/init.js:/docker-entrypoint-initdb.d/init.js
    ports:
      - "27017:27017"
    networks:
      - neuralrecon_network
    healthcheck:
      test: echo 'db.adminCommand("ping")' | mongosh localhost:27017/test -u ${MONGO_USERNAME} -p ${MONGO_PASSWORD}
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis (캐싱)
  redis:
    image: redis:7-alpine
    container_name: neuralrecon-redis
    ports:
      - "6379:6379"
    networks:
      - neuralrecon_network
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # FastAPI Backend
  backend:
    build:
      context: ./apps/backend
      dockerfile: Dockerfile
    container_name: neuralrecon-backend
    environment:
      DATABASE_URL: postgresql://neuralrecon_user:${POSTGRES_PASSWORD}@postgres:5432/neuralrecon_db
      MONGODB_URL: mongodb://${MONGO_USERNAME}:${MONGO_PASSWORD}@mongodb:27017/neuralrecon?authSource=admin
      REDIS_URL: redis://redis:6379/0
      SECRET_KEY: ${SECRET_KEY}
      ENVIRONMENT: ${ENVIRONMENT:-production}
      CORS_ORIGINS: ${CORS_ORIGINS}
      LOG_LEVEL: INFO
      WORKERS: 4
    ports:
      - "8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
      mongodb:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./data/uploads:/data/uploads
      - ./data/models:/data/models
      - ./logs:/app/logs
    networks:
      - neuralrecon_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # React Frontend
  frontend:
    build:
      context: ./apps/frontend
      dockerfile: Dockerfile
      args:
        VITE_API_URL: ${VITE_API_URL}
        VITE_WS_URL: ${VITE_WS_URL}
    container_name: neuralrecon-frontend
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./apps/frontend/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certs:/etc/nginx/certs:ro
    depends_on:
      - backend
    networks:
      - neuralrecon_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:80"]
      interval: 30s
      timeout: 10s
      retries: 3

  # Nginx Reverse Proxy
  nginx:
    image: nginx:alpine
    container_name: neuralrecon-nginx
    ports:
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl.conf:/etc/nginx/ssl.conf:ro
      - ./certs:/etc/nginx/certs:ro
    depends_on:
      - backend
      - frontend
    networks:
      - neuralrecon_network

  # Prometheus (모니터링)
  prometheus:
    image: prom/prometheus:latest
    container_name: neuralrecon-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
    networks:
      - neuralrecon_network

  # Grafana (대시보드)
  grafana:
    image: grafana/grafana:latest
    container_name: neuralrecon-grafana
    ports:
      - "3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD}
      GF_USERS_ALLOW_SIGN_UP: 'false'
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards:ro
      - ./monitoring/grafana/datasources:/etc/grafana/provisioning/datasources:ro
    depends_on:
      - prometheus
    networks:
      - neuralrecon_network

volumes:
  postgres_data:
  mongodb_data:
  prometheus_data:
  grafana_data:

networks:
  neuralrecon_network:
    driver: bridge
```

## 1-2. Backend Dockerfile

```dockerfile
# apps/backend/Dockerfile

FROM python:3.11-slim

WORKDIR /app

# 시스템 패키지
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Python 패키지
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 앱 코드
COPY . .

# 로그 디렉토리
RUN mkdir -p /app/logs

# 포트
EXPOSE 8000

# 실행
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

## 1-3. Frontend Dockerfile

```dockerfile
# apps/frontend/Dockerfile

FROM node:18-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

ARG VITE_API_URL=http://localhost:8000/api
ARG VITE_WS_URL=ws://localhost:8000/ws
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_WS_URL=$VITE_WS_URL

RUN npm run build

# Production stage
FROM nginx:alpine

COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
COPY ssl.conf /etc/nginx/ssl.conf

EXPOSE 80 443

CMD ["nginx", "-g", "daemon off;"]
```

---

# 파트 2: 환경 설정

## 2-1. .env.example

```bash
# Database
POSTGRES_PASSWORD=secure_postgres_password_here
MONGO_USERNAME=neuralrecon_admin
MONGO_PASSWORD=secure_mongo_password_here

# Application
SECRET_KEY=your_super_secret_key_change_in_production
ENVIRONMENT=production
WORKERS=4

# API
CORS_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
API_BASE_URL=https://api.yourdomain.com

# Frontend
VITE_API_URL=https://api.yourdomain.com/api
VITE_WS_URL=wss://api.yourdomain.com/ws

# JWT
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Storage
UPLOAD_MAX_SIZE_MB=500
STORAGE_PATH=/data/uploads

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Monitoring
GRAFANA_PASSWORD=secure_grafana_password

# Stripe (결제)
STRIPE_API_KEY=sk_live_xxx
STRIPE_WEBHOOK_SECRET=whsec_xxx

# AWS (선택)
AWS_ACCESS_KEY_ID=xxx
AWS_SECRET_ACCESS_KEY=xxx
AWS_S3_BUCKET=neuralrecon-scans
AWS_REGION=us-east-1

# Sentry (에러 모니터링)
SENTRY_DSN=https://xxx@xxx.ingest.sentry.io/xxx
```

## 2-2. 프로덕션 설정 (production.env)

```bash
# 프로덕션용 설정
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING

# 강화된 보안
SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
SESSION_TIMEOUT_MINUTES=30
MAX_LOGIN_ATTEMPTS=5
LOCKOUT_DURATION_MINUTES=15

# 성능
WORKERS=8
MAX_CONNECTIONS=100
CONNECTION_TIMEOUT=30

# SSL/TLS
SSL_CERT_PATH=/etc/nginx/certs/cert.pem
SSL_KEY_PATH=/etc/nginx/certs/key.pem

# Rate Limiting
RATE_LIMIT_REQUESTS=1000
RATE_LIMIT_PERIOD_SECONDS=60

# CORS (프로덕션)
CORS_ORIGINS=https://yourdomain.com

# Database (프로덕션)
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10
```

---

# 파트 3: GitHub Actions CI/CD

## 3-1. .github/workflows/deploy.yml

```yaml
name: Deploy to Production

on:
  push:
    branches:
      - main
  pull_request:
    branches:
      - main

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432

      mongodb:
        image: mongo:7.0
        options: >-
          --health-cmd "echo 'db.adminCommand(\"ping\")' | mongosh"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 27017:27017

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install backend dependencies
        run: |
          cd apps/backend
          pip install -r requirements.txt

      - name: Run backend tests
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/test
          MONGODB_URL: mongodb://localhost:27017/test
        run: |
          cd apps/backend
          pytest tests/ -v --cov=app

      - name: Set up Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'

      - name: Install frontend dependencies
        run: |
          cd apps/frontend
          npm ci

      - name: Build frontend
        run: |
          cd apps/frontend
          npm run build

      - name: Run frontend tests
        run: |
          cd apps/frontend
          npm run test

  build:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write

    steps:
      - uses: actions/checkout@v4

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2

      - name: Log in to Container Registry
        if: github.event_name != 'pull_request'
        uses: docker/login-action@v2
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Extract metadata (backend)
        id: meta-backend
        uses: docker/metadata-action@v4
        with:
          images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-backend
          tags: |
            type=ref,event=branch
            type=semver,pattern={{version}}
            type=sha

      - name: Build and push backend
        if: github.event_name != 'pull_request'
        uses: docker/build-push-action@v4
        with:
          context: ./apps/backend
          push: true
          tags: ${{ steps.meta-backend.outputs.tags }}
          labels: ${{ steps.meta-backend.outputs.labels }}

      - name: Extract metadata (frontend)
        id: meta-frontend
        uses: docker/metadata-action@v4
        with:
          images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-frontend
          tags: |
            type=ref,event=branch
            type=semver,pattern={{version}}
            type=sha

      - name: Build and push frontend
        if: github.event_name != 'pull_request'
        uses: docker/build-push-action@v4
        with:
          context: ./apps/frontend
          push: true
          tags: ${{ steps.meta-frontend.outputs.tags }}
          labels: ${{ steps.meta-frontend.outputs.labels }}

  deploy:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'

    steps:
      - uses: actions/checkout@v4

      - name: Deploy to production server
        uses: appleboy/ssh-action@master
        with:
          host: ${{ secrets.PROD_SERVER_HOST }}
          username: ${{ secrets.PROD_SERVER_USER }}
          key: ${{ secrets.PROD_SERVER_KEY }}
          script: |
            cd /app/neuralrecon
            git pull origin main
            
            # 환경 변수 업데이트
            cp .env.example .env.production
            
            # Docker Compose 재배포
            docker-compose -f docker-compose.yml down
            docker-compose -f docker-compose.yml pull
            docker-compose -f docker-compose.yml up -d
            
            # 데이터베이스 마이그레이션
            docker-compose exec -T backend alembic upgrade head
            
            # 헬스 체크
            sleep 10
            curl -f http://localhost:8000/health || exit 1

      - name: Notify deployment
        if: always()
        uses: 8398a7/action-slack@v3
        with:
          status: ${{ job.status }}
          text: 'Deployment to production ${{ job.status }}'
          webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

---

# 파트 4: 모니터링 설정

## 4-1. Prometheus 설정

```yaml
# monitoring/prometheus.yml

global:
  scrape_interval: 15s
  evaluation_interval: 15s

alerting:
  alertmanagers:
    - static_configs:
        - targets:
            - alertmanager:9093

rule_files:
  - "rules.yml"

scrape_configs:
  - job_name: 'neuralrecon-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: '/metrics'
    scrape_interval: 10s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'mongodb'
    static_configs:
      - targets: ['mongodb-exporter:9216']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
```

## 4-2. Grafana 대시보드 (JSON)

```json
{
  "dashboard": {
    "title": "NeuralRecon System Monitoring",
    "panels": [
      {
        "title": "API Response Time",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))"
          }
        ]
      },
      {
        "title": "Database Connections",
        "targets": [
          {
            "expr": "pg_stat_activity_count"
          }
        ]
      },
      {
        "title": "GPU Memory Usage",
        "targets": [
          {
            "expr": "nvidia_smi_memory_used_mb"
          }
        ]
      },
      {
        "title": "Scan Processing Rate",
        "targets": [
          {
            "expr": "rate(scans_processed_total[5m])"
          }
        ]
      }
    ]
  }
}
```

---

# 파트 5: 배포 체크리스트

## 5-1. 사전 배포 준비

```bash
# 1️⃣ 코드 준비
□ 모든 테스트 통과
□ 코드 리뷰 완료
□ 보안 스캔 완료
□ 성능 테스트 완료

# 2️⃣ 환경 설정
□ .env.production 준비
□ SSL 인증서 준비 (Let's Encrypt)
□ 데이터베이스 백업
□ 설정 변수 암호화

# 3️⃣ 인프라
□ 서버 용량 확인
□ 네트워크 설정 확인
□ DNS 설정 확인
□ 방화벽 규칙 확인

# 4️⃣ 모니터링
□ Prometheus 설정
□ Grafana 대시보드
□ 알림 설정
□ 로깅 설정
```

## 5-2. 배포 명령어

```bash
# 1️⃣ 프로덕션 서버 준비
ssh admin@prod-server
cd /app/neuralrecon

# 2️⃣ 코드 가져오기
git pull origin main

# 3️⃣ 환경 설정
cp .env.example .env.production
nano .env.production  # 실제 값 입력

# 4️⃣ SSL 설정
certbot certonly --standalone -d yourdomain.com
cp /etc/letsencrypt/live/yourdomain.com/cert.pem ./certs/
cp /etc/letsencrypt/live/yourdomain.com/privkey.pem ./certs/

# 5️⃣ Docker Compose 실행
docker-compose -f docker-compose.yml build
docker-compose -f docker-compose.yml up -d

# 6️⃣ 헬스 체크
curl http://localhost:8000/health
curl http://localhost:80

# 7️⃣ 로그 확인
docker-compose logs -f backend
docker-compose logs -f frontend

# 8️⃣ 데이터베이스 마이그레이션
docker-compose exec backend alembic upgrade head

# 9️⃣ 테스트
docker-compose exec backend pytest tests/

# 🔟 완료
echo "✅ Deployment successful!"
```

---

**완벽합니다! 🎉 프로덕션 배포 준비 완료!**

**지금 바로 배포하세요!** 🚀

```bash
# 로컬 개발 환경
docker-compose up -d

# 프로덕션 배포
git push origin main  # GitHub Actions가 자동으로 배포
```

**프로덕션 대시보드:**
- API: https://api.yourdomain.com
- Frontend: https://yourdomain.com
- Grafana: https://monitoring.yourdomain.com
