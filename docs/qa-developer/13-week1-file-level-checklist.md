# Week 1 File-Level Checklist (2-Day Detail)

## 목표
Week 1 안에 통합 문서/구조/스키마 초안/QA 추적 구조를 완료한다.

## Sprint 1 (Day 1-2): 범위 고정 + 문서 정렬

### 작업 파일
- `README.md`
- `docs/project-charter.md`
- `docs/integration-strategy.md`
- `docs/repo-merge-plan.md`
- `docs/tasks.md`
- `docs/branch-strategy.md`

### 체크리스트
- [ ] 프로젝트 포지셔닝을 Edge Observer로 명확히 기술
- [ ] `visionMapper` 역할/`edge_reader` 역할 분리 문장 고정
- [ ] MVP 범위와 Non-goal 분리
- [ ] 브랜치 전략에 `feat/edge-observer-mvp` 포함
- [ ] 문서 간 용어 통일 (session/event/snapshot/extraction)

### QA 검증
- [ ] 문서 충돌/중복 섹션 점검
- [ ] markdown lint 경고 0건

### 커밋 예시
- `docs: align integration scope and architecture docs`

---

## Sprint 2 (Day 3-4): 폴더 구조 + 계약 초안

### 작업 파일/경로
- `apps/edge-agent/README.md`
- `apps/backend-api/README.md`
- `packages/vision-mapper/README.md`
- `packages/event-engine/README.md`
- `packages/doc-generator/README.md`
- `packages/shared-types/README.md`
- `docs/design.md`
- `docs/api-contract.md`
- `docs/data-model.md`

### 체크리스트
- [ ] 앱/패키지 책임 분리 설명 추가
- [ ] API contract에 edge local API와 backend API 분리
- [ ] data model에 raw/feature/metric 분리 원칙 반영
- [ ] sync queue 상태 값 정의
- [ ] 이벤트 enum 후보 목록 문서화

### QA 검증
- [ ] 문서 간 엔티티 명칭 일치
- [ ] API endpoint와 데이터 모델 매핑 확인

### 커밋 예시
- `chore: create target app and package structure docs`
- `docs: define api contract and data model baseline`

---

## Sprint 3 (Day 5-6): DB/QA 운영 준비

### 작업 파일
- `docs/qa-developer/03-validation-matrix.md`
- `docs/qa-developer/04-boundary-conditions-playbook.md`
- `docs/qa-developer/05-automation-plan.md`
- `docs/qa-developer/07-release-qa-gate.md`
- `docs/qa-developer/10-implementation-commit-plan.md`
- `docs/qa-developer/11-data-pipeline-doe-db-crud.md`

### 신규 생성 권장(코드 시작 시점)
- `packages/shared-types/src/models/`
- `apps/backend-api/app/models/`
- `apps/backend-api/app/repositories/`
- `apps/backend-api/app/api/v1/`
- `tests/unit/`
- `tests/integration/`
- `tests/boundary/`

### 체크리스트
- [ ] FR -> TestCase -> Evidence 매트릭스 최소 10행 작성
- [ ] 경계조건 카탈로그(시간/데이터/파일/네트워크/스토리지/하드웨어) 완성
- [ ] QA 게이트 PASS/HOLD 기준 확정
- [ ] Commit plan과 실제 브랜치 네이밍 일치
- [ ] DOE 요인/반응값 표 1차 확정

### QA 검증
- [ ] 주간 리포트 템플릿에 KPI/KRI 항목 포함
- [ ] 결함 템플릿에 재현 정보 필드 누락 없음

### 커밋 예시
- `docs(qa): finalize validation boundary and release gate templates`
- `docs(data): define pipeline doe and db-crud strategy`

---

## Week 1 종료 기준 (Definition of Done)
- [ ] 문서 패키지 상호참조 링크가 정상 동작
- [ ] 파일 구조와 책임이 README에서 설명 가능
- [ ] QA 팀이 매트릭스 기반으로 테스트 실행 가능
- [ ] 다음 주(스키마 코드화)로 바로 전환 가능한 상태
