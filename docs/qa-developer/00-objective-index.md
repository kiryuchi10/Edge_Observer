# QA Objective Index

## QA Mission
Edge Observer의 기능 안정성, 데이터 신뢰성, 문서화 완성도를 반복 가능하게 보장한다.

## Quality Objectives
- O1: 핵심 API/파이프라인 회귀 결함 0건으로 릴리즈
- O2: 경계조건 테스트 커버리지 주차별 증가
- O3: 테스트 결과와 결함 이력을 문서로 추적 가능하게 유지
- O4: 반복 수동 QA 항목의 자동화 비율 지속 확대

## KPI Index
- K1: 테스트 통과율 (%)
- K2: 결함 재오픈율 (%)
- K3: Critical/High 결함 SLA 준수율 (%)
- K4: 경계조건 시나리오 자동화율 (%)
- K5: 릴리즈 게이트 통과율 (%)

## Document Index
- Scope/Checklist: `01-qa-scope-checklist.md`
- Test Strategy: `02-test-strategy.md`
- Validation Matrix: `03-validation-matrix.md`
- Boundary Playbook: `04-boundary-conditions-playbook.md`
- Automation Plan: `05-automation-plan.md`
- Defect Triage: `06-defect-triage-template.md`
- Release Gate: `07-release-qa-gate.md`
- Weekly Report: `08-weekly-qa-report-template.md`
- AIHub Dataset Fit: `09-aihub-dataset-fit-analysis.md`
- Implementation Commit Plan: `10-implementation-commit-plan.md`
- Data Pipeline/DOE/DB CRUD: `11-data-pipeline-doe-db-crud.md`
- 8-Week Execution Roadmap: `12-execution-roadmap-8weeks-2day-sprints.md`
- Week 1 File Checklist: `13-week1-file-level-checklist.md`

## Ownership
- QA Lead: 전략, 게이트 승인
- Backend QA Owner: API/서비스 검증
- Edge QA Owner: 디바이스/오프라인 시나리오 검증
- Dev Owner: 결함 수정/회귀 대응
