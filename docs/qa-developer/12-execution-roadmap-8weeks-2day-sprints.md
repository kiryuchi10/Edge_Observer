# Execution Roadmap (8 Weeks + 2-Day Sprints)

## 목적
문서 수준을 넘어서 실제 구현/검증/커밋이 가능한 운영 단위로 분해한다.

## 운영 원칙
- 주 단위: 아키텍처 목표 관리
- 2일 단위: 구현/검증/커밋 산출
- 모든 스프린트 종료 시: 테스트 로그 + 문서 업데이트

## Week 1: Integration Foundation
- Sprint 1 (Day 1-2): 통합 범위 확정 + 브랜치/문서
- Sprint 2 (Day 3-4): 목표 구조 생성 + shared contract 초안
- Sprint 3 (Day 5-6): DB 스키마 초안 + QA 기준 연결

## Week 2: Schema and Storage
- Sprint 4 (Day 7-8): SQLAlchemy/Pydantic 스키마 확정
- Sprint 5 (Day 9-10): migration 및 repository 기본 CRUD
- Sprint 6 (Day 11-12): session/event/snapshot 통합 테스트

## Week 3: Vision Mapper Integration
- Sprint 7 (Day 13-14): calibration/aruco/measure 이식
- Sprint 8 (Day 15-16): ROI 인터페이스 정리
- Sprint 9 (Day 17-18): edge-agent 연결 및 샘플 검증

## Week 4: Ingestion Pipelines
- Sprint 10 (Day 19-20): video ingest + frame sampler
- Sprint 11 (Day 21-22): pdf ingest + page split
- Sprint 12 (Day 23-24): audio ingest + segment split

## Week 5: Extraction Pipelines
- Sprint 13 (Day 25-26): OCR frame/page extraction
- Sprint 14 (Day 27-28): STT extraction + metadata
- Sprint 15 (Day 29-30): extraction persistence + evidence snapshot

## Week 6: CRUD APIs and Review Workflow
- Sprint 16 (Day 31-32): core entity CRUD
- Sprint 17 (Day 33-34): review status + audit logs
- Sprint 18 (Day 35-36): API contract tests + regression suite

## Week 7: Analytics, A/B, DOE
- Sprint 19 (Day 37-38): metric_runs and confidence interval utility
- Sprint 20 (Day 39-40): A/B test schema and compare API
- Sprint 21 (Day 41-42): DOE experiments and acceptable ranges

## Week 8: Reporting and Edge Hardening
- Sprint 22 (Day 43-44): Markdown/JSON report generator
- Sprint 23 (Day 45-46): evidence review flow and approval path
- Sprint 24 (Day 47-48): Pi optimization + deployment script + demo

## 커밋 리듬
- 2일 스프린트당 최소 1개 기능 커밋 + 1개 QA/문서 커밋
- 스키마 변경 시 migration + contract 문서 동시 커밋

## Exit Criteria
- 업로드 -> 추출 -> 저장 -> 검수 -> 보고서 생성 흐름 E2E 성공
- Critical 결함 0건, High 결함 승인 없는 미해결 0건
