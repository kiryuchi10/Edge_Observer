# Edge Observer (Repositioned from Edge Reader)

Edge-first experimental vision and auto-documentation platform for Raspberry Pi + optional MCU trigger nodes.

`edge_reader` is now positioned as an integration base that combines:

- `visionMapper` style ROI/calibration/coordinate logic
- edge runtime for ingestion, event logging, OCR triggers, and report generation

## Core Direction

- edge-first, event-driven runtime
- lightweight ROI-based analysis by default
- offline-capable local operation
- optional backend sync for heavy analytics or RAG

## Proposed Structure

- `docs/`: architecture, contracts, roadmap, deployment
- `apps/edge-agent`: on-device runtime for Pi (separate process on the device; not merged into the cloud server)
- `apps/backend-api`: **single unified backend** entry (`app.main`): `/api/v1/*` platform API plus optional legacy MVP routes (`/ingest`, `/analysis`, `/chat`, `/healthz`) mounted from `apps/backend`
- `apps/backend`: legacy multimodal MVP package (still imported by unified server; can be split into `packages/` later)
- `packages/vision-mapper`: reusable ROI/calibration utilities
- `packages/event-engine`: trigger and event logic
- `packages/doc-generator`: Markdown/JSON report generation
- `packages/shared-types`: shared contracts and schemas

## Documentation First

- **브랜치·계획 추적**: [`docs/plans/BRANCH_REGISTRY.md`](docs/plans/BRANCH_REGISTRY.md) — 브랜치별 목적, 전용 계획 MD, 실행 상태, 구현 리스트

See the docs package for the integration plan:

- `docs/project-charter.md`
- `docs/integration-strategy.md`
- `docs/repo-merge-plan.md`
- `docs/requirements.md`
- `docs/design.md`
- `docs/tasks.md`

## Implementation Principles

- thin API routes, logic in services/pipelines
- append-only raw event records
- explicit schemas/contracts for all endpoints
- queue-based deferred sync for unstable networks

## Status

Current milestone: docs and repository restructuring baseline for Edge Observer MVP.

## Backend API (device registry + telemetry + validation gates)

FastAPI service under `apps/backend-api` implements `/api/v1` routes from the integration prompts (devices, telemetry, commands, measurements, calibrations, CAD jobs, validation, spec documents).

Run locally (unified):

```bash
# from repository root (recommended)
python scripts/start_unified_backend.py
```

Or:

```bash
cd apps/backend-api
set PYTHONPATH=.
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Edge agent (field device, separate port):

```bash
cd apps/edge-agent
set PYTHONPATH=.
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8020
```

**Edge agent — optional vision / deep learning** (YOLOv8, Mask R-CNN, SfM helpers; see `references/dl_models_on_edge_agent.txt`):

```bash
pip install -r requirements.txt -r requirements-ml.txt
cd apps/edge-agent
set PYTHONPATH=.
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8020
```

HTTP: `GET /v1/vision/ml-status`, `POST /v1/vision/yolo/detect`, `POST /v1/vision/maskrcnn/segment`, `POST /v1/vision/yolo/skeleton-hint`.

**KPI 통합 대시보드 엔트리 (React+Vite)** — `COMPLETE_KPI_*` 명세 반영 페이지형 UI:

```bash
cd frontend/kpi-dashboard
npm install
# 회사망에서 인증서 오류 시(일시): npm install --strict-ssl=false
npm run dev -- --host --port 5180   # 통합백엔드 :8000, edge-agent :8020 과 프록시 연동
```

Tests:

```bash
cd apps/backend-api
set PYTHONPATH=.
python -m pytest tests -q
```

## Dashboard 문서 자동화 (Jinja2 XML)

DB 관계(Device→Telemetry/Command, Measurement→CAD)를 파싱해 KPI/형상 XML 문서를 생성할 수 있습니다.

```bash
pip install -r requirements-dev.txt
python scripts/generate_dashboard_docs.py list --limit 30
python scripts/generate_dashboard_docs.py render --output docs/generated/kpi_shape_report.xml
```
