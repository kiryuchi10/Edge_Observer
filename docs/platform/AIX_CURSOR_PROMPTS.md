# AiX Decision System - Cursor Developer Prompts

아래 프롬프트는 반도체 제조 최적화용 서비스(FDC/DoE/ML/Recommendation/Coupling/Dashboard)를 생산 환경 수준으로 구현하기 위한 템플릿입니다.

## 1) FDC Drift Sentinel
`@Prompt: FDC-Drift-Detection`

- 목표: PELT + EWMA + Isolation Forest 기반 실시간 편차 감지
- API:
  - `POST /fdc/sensor-data`
  - `GET /fdc/alarms`
  - `POST /fdc/alarms/{id}/acknowledge`
  - `WS /ws/fdc/realtime`
- 파일:
  - `app/engines/drift_detector.py`
  - `app/models/alarm.py`
  - `app/api/fdc.py`
  - `app/services/fdc_service.py`
  - `tests/test_drift_detection.py`

## 2) Adaptive DoE Planner
`@Prompt: DoE-Optimizer`

- 목표: factorial/CCD/Bayesian Optimization 기반 실험 추천
- API:
  - `POST /doe/experiments`
  - `GET /doe/next-experiment`
  - `POST /doe/experiments/{id}/results`
  - `GET /doe/process-windows`
- 파일:
  - `app/engines/doe_optimizer.py`
  - `app/engines/surrogate_model.py`
  - `app/models/experiment.py`
  - `app/api/doe.py`
  - `app/services/doe_service.py`

## 3) ML Pipeline Automation
`@Prompt: ML-Pipeline-Ensemble`

- 목표: RF/SVM/NN/XGBoost 자동 튜닝 + 앙상블 + 자동 배포
- API:
  - `POST /ml/pipeline/train`
  - `GET /ml/pipeline/status`
  - `GET /ml/models`
  - `POST /ml/models/{id}/deploy`
- 파일:
  - `app/engines/ml_pipeline.py`
  - `app/engines/ensemble_factory.py`
  - `app/models/model_registry.py`
  - `app/api/ml.py`
  - `app/tasks/ml_tasks.py`

## 4) AI Recommendations
`@Prompt: AI-Recommendations`

- 목표: FDC 이벤트 기반 회복 액션 + 검증 실험 추천
- API:
  - `POST /recommendations/generate`
  - `GET /recommendations`
  - `POST /recommendations/{id}/approve`
  - `POST /recommendations/{id}/reject`
- 파일:
  - `app/engines/recommender.py`
  - `app/engines/risk_assessor.py`
  - `app/models/recommendation.py`
  - `app/api/recommendations.py`
  - `app/services/recommendation_service.py`

## 5) FDC-DoE Coupling
`@Prompt: Coupling-Integration`

- 목표: 이벤트 기반 폐루프 최적화(자동 트리거 + 롤백 + 가드레일)
- API:
  - `GET /coupling/status`
  - `POST /coupling/enable`
  - `POST /coupling/disable`
  - `GET /coupling/history`
- 파일:
  - `app/services/coupling_service.py`
  - `app/events/event_bus.py`
  - `app/workflows/auto_workflow.py`
  - `app/api/coupling.py`

## 6) Dashboard Frontend
`@Prompt: Dashboard-Frontend`

- 목표: FDC/DoE/ML 상태 통합 실시간 대시보드
- 파일:
  - `src/pages/Dashboard.tsx`
  - `src/components/KpiCard.tsx`
  - `src/components/SensorChart.tsx`
  - `src/components/AlarmPanel.tsx`
  - `src/hooks/useWebSocket.ts`
  - `src/api/dashboard.ts`

## 7) WebSocket Server
`@Prompt: WebSocket-RealTime`

- 목표: 1000+ 동시 연결, heartbeat, pub/sub 기반 브로드캐스트
- 채널:
  - `/sensor`, `/alarms`, `/recommendations`, `/doe`

## 8) Database & Migration
`@Prompt: Database-Schema`

- MySQL 핵심 테이블:
  - `sensors`, `alarms`, `experiments`, `experiment_results`
  - `recommendations`, `ml_models`, `process_windows`, `audit_logs`
- InfluxDB:
  - measurement: `sensor_readings`

## 9) Security & Auth
`@Prompt: RBAC-Security`

- JWT + RBAC(`Manager`, `Engineer`, `Viewer`) + 감사 로깅

## 10) Test Suite
`@Prompt: Testing-Suite`

- `pytest`, `pytest-asyncio`, `hypothesis`
- 범위: unit + integration + E2E + performance
