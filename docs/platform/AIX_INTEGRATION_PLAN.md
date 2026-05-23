# AiX Research & Ops Suite - Integration Plan

## 1. 제품 구조

권장: **Monorepo + shared packages**.

```text
aix-research-suite/
  apps/
    aix-decision
    workflow-sorter
    experiment-master
    biostat-advisor
    suite-dashboard
  packages/
    shared-auth
    shared-ui
    shared-types
  docs/
    BIOSTAT_*.md
    api-contract.md
```

## 2. 앱 역할

- `aix-decision`: 문서 RAG, SOP/지식 검색
- `workflow-sorter`: RCA/DOE/CAPA 워크플로 생성
- `experiment-master`: 실험 계획/일정/인력/장비 관리
- `biostat-advisor`: 통계 검정 선택, 코드 생성, 결과 해석
- `suite-dashboard`: 통합 KPI, 상태, 경보, 액션 허브

## 3. LLM 라우팅 전략

- 일반 RAG: 문서 검색/요약
- 통계 의사결정: 검정 선택 트리 + 근거 제시
- 코드 생성: R/Python 분석 코드 자동 작성
- 보고서 작성: 임상/실험 보고서 템플릿 변환
- 규칙: **계산은 통계 엔진, LLM은 설명과 초안**

## 4. ExperimentMaster 확장

기존 Shift 기능(교대/인력) 유지 + 실험 PM 확장:
- 실험 정의(프로토콜, 가설, 설계)
- 일정(캘린더, 장비 예약, 샘플 타임라인)
- 샘플 추적(collection -> processing -> storage)
- 팀 배정(PI/연구원/분석가)
- DOE 설계 및 실행 상태 추적

## 5. 데이터 흐름

1. 실험 생성 및 문서 업로드
2. 문서 인덱싱(RAG)
3. BioStat 권고(검정/가정/보정)
4. Workflow 생성(DOE/CAPA)
5. 일정/인력/장비 배정
6. 결과 수집 후 통계 리포트 자동 생성

## 6. 포트 제안

- Dashboard: `3000`
- Frontend apps: `3001`~`3004`
- Backend APIs: `8001`~`8004`
- PostgreSQL: `5432`
- Redis: `6379`

## 7. 통합 우선순위

1. `shared-auth`, `shared-types`
2. `aix-decision` + BIOSTAT 문서 인덱싱
3. `biostat-advisor` MVP
4. `experiment-master` 실험 모듈
5. `workflow-sorter` biostat framework
6. 앱 간 이벤트 연동
7. 통합 대시보드 완성
