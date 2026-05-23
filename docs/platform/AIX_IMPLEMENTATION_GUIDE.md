# AiX Decision System - Implementation Guide

## 1. 시스템 개요

목표: 반도체 제조 최적화를 위한 FDC + DoE + ML + Recommendation + 실시간 Dashboard 통합.

핵심 흐름:
1. 센서 수집
2. 편차 감지(FDC)
3. 알람 및 권장 생성
4. DoE 실험 추천/검증
5. ML 모델 자동 학습/배포
6. 대시보드 실시간 모니터링

## 2. 백엔드 구현 순서

1. `core/`: 설정, DB, 로깅, 보안
2. `models/`: alarm/experiment/recommendation/ml_model/audit
3. `engines/`: drift/doe/ml/recommender/coupling
4. `services/`: 오케스트레이션 계층
5. `api/`: REST + WebSocket
6. `tasks/`: Celery 비동기 처리
7. `tests/`: unit/integration/perf

## 3. 프론트 구현 순서

1. Dashboard 페이지 골격
2. KPI 카드
3. 센서 실시간 차트
4. 알람 패널 + 권장 카드
5. DoE 상태/추천
6. WebSocket 훅 + 상태 저장소 통합

## 4. API 표준

- FDC:
  - `POST /fdc/sensor-data`
  - `GET /fdc/alarms`
  - `POST /fdc/alarms/{id}/acknowledge`
- DoE:
  - `POST /doe/experiments`
  - `GET /doe/next-experiment`
  - `POST /doe/experiments/{id}/results`
- ML:
  - `POST /ml/pipeline/train`
  - `GET /ml/pipeline/status`
  - `GET /ml/models`
  - `POST /ml/models/{id}/deploy`
- Recommendation:
  - `POST /recommendations/generate`
  - `GET /recommendations`
  - `POST /recommendations/{id}/approve|reject`

## 5. 실시간 통신

- WebSocket 채널:
  - `sensor`
  - `alarms`
  - `recommendations`
  - `doe_status`
  - `ml_progress`
- heartbeat + reconnect + subscription 필수

## 6. 배포

- 개발: Docker Compose
- 운영: Kubernetes + CI/CD
- 모니터링: Prometheus + Grafana
- 로그: 구조화 JSON 로그 + 감사 로그 테이블

## 7. 품질 게이트

- 유닛/통합/경계 테스트 통과
- API schema 검증 통과
- 성능 임계:
  - ingestion >= 1000 points/sec
  - drift detection < 5s
  - dashboard response < 100ms

## 8. 주의사항

- 수치 계산/통계 판정은 엔진에서 수행
- LLM은 설명/초안/요약 전용으로 제한
- 모든 자동 액션은 감사 로그와 승인 워크플로를 남김
