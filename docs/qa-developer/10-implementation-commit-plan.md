# Implementation + Commit Plan (Step-by-step)

## 목적
코드 구현과 커밋을 작은 단위로 쪼개 QA 검증 가능성을 높이고, 롤백/리뷰 리스크를 줄인다.

## 브랜치 전략
- 기준 브랜치: `feat/edge-observer-mvp`
- 하위 브랜치:
  - `feat/data-pipeline-foundation`
  - `feat/schema-and-db-crud`
  - `feat/event-engine-boundary-tests`
  - `feat/reporting-and-qa-automation`

## 단계별 구현/커밋

### Commit 1: Data Intake Skeleton
- 내용:
  - `apps/edge-agent`에 ingestion 파이프라인 골격 추가
  - 입력 메타데이터 스키마 초안 작성
- QA 체크:
  - 샘플 파일 인식/메타 추출 테스트
  - 실패 로그 포맷 확인
- 커밋 메시지 예시:
  - `feat: add edge data intake skeleton and metadata schema`

### Commit 2: Data Cleaning/Preprocessing
- 내용:
  - 전처리 모듈(프레임 샘플링, 텍스트 정규화, 음성 메타 정리) 추가
  - invalid/null/format 에러 핸들링
- QA 체크:
  - 경계값 입력(빈 파일, 손상 데이터, 극단 길이) 테스트
- 커밋 메시지 예시:
  - `feat: implement preprocessing pipeline with boundary guards`

### Commit 3: Schema + Database CRUD
- 내용:
  - `packages/shared-types`에 스키마 고정
  - SQLite CRUD repository 추가(session/event/snapshot/extraction)
- QA 체크:
  - create/read/update/delete 통합 테스트
  - 트랜잭션 롤백 테스트
- 커밋 메시지 예시:
  - `feat: add shared schemas and sqlite CRUD repositories`

### Commit 4: Event Engine + Boundary Automation
- 내용:
  - 이벤트 규칙 엔진 및 트리거 평가기 추가
  - 경계조건 테스트 자동화 세트(`tests/boundary`) 추가
- QA 체크:
  - threshold edge, null signal, out-of-range ROI
- 커밋 메시지 예시:
  - `feat: add event engine and boundary condition automated tests`

### Commit 5: Report + Validation Artifacts
- 내용:
  - Markdown/JSON 보고서 생성
  - validation matrix 출력 아티팩트 생성
- QA 체크:
  - 보고서 필수 섹션 존재 여부
  - 이벤트-보고서 정합성 검증
- 커밋 메시지 예시:
  - `feat: generate md/json reports and validation artifacts`

### Commit 6: CI QA Gate
- 내용:
  - lint/unit/integration/boundary 파이프라인 구성
  - release QA gate 체크리스트 자동 검증
- QA 체크:
  - CI 실패 시 원인 분류 및 리포트 저장
- 커밋 메시지 예시:
  - `ci: add qa gate pipeline for lint test boundary suites`

## 운영 규칙
- 커밋 당 하나의 책임만 포함
- 스키마 변경 시 반드시 마이그레이션/문서 동시 업데이트
- 결함 수정 커밋은 재현 테스트 포함
