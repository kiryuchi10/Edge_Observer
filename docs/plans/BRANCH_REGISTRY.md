# 브랜치 레지스트리 (계획 · 실행 · 문서 · 구현)

**목적**: 브랜치마다 **왜 있는지**, **계획 문서가 있는지**, **실행 상태**, **무엇이 구현됐는지**를 한 파일에서 추적합니다.  
**위치**: `docs/plans/BRANCH_REGISTRY.md` (본 파일)  
**갱신 시점**: 브랜치 생성·머지·주요 PR 전후, 분기 말.

---

## 1. 상태·표기 설명

| 열 | 의미 |
|----|------|
| **전용 계획 MD** | 이 브랜치만을 위한 업무/기술 계획서 경로. 없으면 `—`. |
| **계획 실행** | `미시작` · `진행중` · `완료` · `보류` · `통합됨` (목표가 `master` 등에 머지됨). |
| **문서** | 사용자/운영 가이드·스펙 등 **리포지토리 내 MD** 존재 여부 (`Y` / `부분` / `N`). |
| **구현 요약** | 코드·구성요소 한줄 목록 (PR 설명과 맞출 것). |

---

## 2. 브랜치별 현황 (로컬 기준 — 원격과 다를 수 있음)

> 아래는 **알려진 맥락 + 저장소 구조**를 반영한 초기값입니다.  
> 각 행의 **계획 실행·구현 요약·날짜**는 담당자가 PR/머지 시마다 수정하세요.

| 브랜치 | 목적 | 전용 계획 MD | 계획 실행 | 문서 | 구현 요약 |
|--------|------|--------------|-----------|------|-----------|
| `master` | 기본 배포·안정 라인 | `planning/smartinspect_1year_weekly_branch_plan/` (참고) | 진행중 | Y (`README.md` 등) | MVP 백엔드·레거시 마운트 등 (브랜치별로 상이) |
| `feature/smartinspect-files-15-cherrypick` | SmartInspect 문서 팩만 `master` 위에 cherry-pick | — | 완료 | Y | `docs/smartinspect-files15/*.md` (5파일) |
| `feature/smartinspect-files-15-docs` | 동일/유사 문서 브랜치(이력 분기 가능) | — | 확인 필요 | Y | 위와 유사 문서 세트 |
| `feature/smartinspect-files-17-docs` | `files (17).zip` — 다음 단계·스타트업·심화 구현 가이드 | — | 진행중 | Y | `docs/smartinspect-files17/*.md` (4파일 incl. README) |
| `feature/zip-apps-webcam3d-stitch-mcp` | ZIP 4종 통합: Webcam3D MCP 대시보드 + panorama stitch + StabStitch2 ref | [`ZIP_APPS_WEBCAM3D_BRANCH_PLAN.md`](ZIP_APPS_WEBCAM3D_BRANCH_PLAN.md) | 진행중 | Y | `apps/webcam3d-backend`, `frontend/webcam3d-dashboard`, `apps/webcam3d-mcp-server`, `vendor/multi-camera-stitching`, `imports/zip-sources/` |
| `feature/smartinspect-gtm-phased-ops` | GTM + **MCP/Figma/Blender** 단계형 코드·문서 | GTM·MCP 업무지시서 | 진행중 | Y | `backend/app/gtm/`, `backend/app/mcp/`, `POST /api/v1/gtm/*`, `POST /api/v1/mcp` |
| `feature/smartinspect-mcp-figma-blender` | MCP·Figma·Blender 전용 분기(권장) | [`SMARTINSPECT_MCP_WORK_ORDER.md`](SMARTINSPECT_MCP_WORK_ORDER.md) | 진행중 | Y | `docs/smartinspect-mcp-figma-blender/`, `backend/app/mcp/` |
| `feature/smartpick-integrated-dashboard-pack` | SmartPick 대시보드 통합 패키지 | — | 확인 필요 | 부분 | `frontend/smartpick-dashboard` 등 (브랜치 확인 후 기입) |
| `feature/kpi-dashboard-entry-complete` | KPI 대시보드 진입/완료 | — | 확인 필요 | 부분 | `frontend/kpi-dashboard` 관련 |
| `feature/kpi-dashboard-integrated-entry` | KPI 통합 진입 | — | 확인 필요 | 부분 | 위와 연계 |
| `feature/ai-deep-learning-models` | AI/딥러닝 모델 실험 | — | 미시작 | N | — |
| `feature/ai-mongodb-vision-integration` | Mongo + 비전 연동 | — | 확인 필요 | N | — |
| `feat/backend-api-shared-types-skeleton` | 공유 타입·API 스켈레톤 | — | 확인 필요 | 부분 | 패키지/타입 스켈레톤 |
| `feat/edge-observer-docs-foundation` | Edge Observer 문서 기반 | — | 확인 필요 | Y | `docs/`·planning 연계 |
| `docs/robotics-delivery-upgrade-docs` | 로보틱스 납품 문서 업그레이드 | — | 확인 필요 | Y | 문서 중심 |
| `docs/smartinspect-master-index-implementation-plans` | SmartInspect 마스터 인덱스·구현 계획 | — | 확인 필요 | Y | planning·docs |
| `program/zip-13-ai-integration-roadmap-2026` | zip-13 AI 로드맵 | — | 확인 필요 | 부분 | planning |

---

## 3. 관련 문서 인덱스 (브랜치 공통)

| 문서 | 용도 |
|------|------|
| [`SMARTINSPECT_GTM_WORK_ORDER.md`](SMARTINSPECT_GTM_WORK_ORDER.md) | GTM 초기·중기·말기 업무지시·파일 맵 |
| [`SMARTINSPECT_MCP_WORK_ORDER.md`](SMARTINSPECT_MCP_WORK_ORDER.md) | MCP·Figma·Blender 초기·중기·말기 |
| [`../smartinspect-month2-6-operations-guide.md`](../smartinspect-month2-6-operations-guide.md) | M2–6 운영·OKR |
| [`../../planning/smartinspect_1year_weekly_branch_plan/README.md`](../../planning/smartinspect_1year_weekly_branch_plan/README.md) | 52주 브랜치·프롬프트 인덱스 |

---

## 4. 새 브랜치 생성 시 체크리스트 (문서 의무)

1. **이름 규칙**: `feature/…` · `fix/…` · `docs/…` — 목적이 이름에서 읽히게.
2. **전용 계획 MD** (권장): `docs/plans/<BRANCH_SLUG>_PLAN.md` 에 목표·비목표·마일스톤·파일 예정 목록.
3. **본 레지스트리**: 위 표에 **한 줄 추가** (또는 기존 행 갱신).
4. **PR 템플릿**에 링크: 계획 MD + 본 레지스트리 행 링크.
5. **머지 후**: 해당 행 `계획 실행` → `통합됨`, 구현 요약을 `master` 기준으로 한 줄 정리.

---

## 5. 브랜치별 “구현 리스트” 상세 (확인된 것만)

### `feature/smartinspect-files-17-docs` (또는 현재 작업 브랜치에 문서만 추가)

- [x] `docs/smartinspect-files17/README.md`
- [x] `SMARTINSPECT_NEXT_STEPS.md`
- [x] `SMARTINSPECT_COMPLETE_STARTUP_GUIDE.md`
- [x] `SMARTINSPECT_ADVANCED_IMPLEMENTATION.md`

### `feature/smartinspect-files-15-cherrypick`

- [x] `docs/smartinspect-files15/README.md`
- [x] `SMARTINSPECT_EDGE_AGENT_COMPLETE.md`
- [x] `SMARTINSPECT_REALTIME_WEBCAM_VISION.md`
- [x] `SMARTINSPECT_WEBCAM_FRONTEND_COMPLETE.md`
- [x] `SMARTINSPECT_REALTIME_FINAL_COMPLETE.md`

### `feature/smartinspect-mcp-figma-blender` (현재 브랜치에 포함 가능)

- [x] `docs/smartinspect-mcp-figma-blender/README.md`
- [x] `docs/smartinspect-mcp-figma-blender/SMARTINSPECT_MCP_FIGMA_BLENDER.md`
- [x] `docs/plans/SMARTINSPECT_MCP_WORK_ORDER.md`
- [x] `backend/app/mcp/` (registry, handlers, mid audit, late figma/blender)
- [x] `backend/app/api/v1/mcp_bridge.py`
- [x] `backend/app/db/models.py` — `McpCallLog`
- [x] `.env.example`
- [x] `backend/tests/test_mcp_early.py`

### `feature/smartinspect-gtm-phased-ops`

- [x] `docs/plans/SMARTINSPECT_GTM_WORK_ORDER.md`
- [x] `docs/smartinspect-month2-6-operations-guide.md` (링크·코드 경로 갱신)
- [x] `backend/app/gtm/` (`early` / `mid` / `late`, `facade`, `contracts`)
- [x] `backend/app/db/models.py` — `GtmEmailSequenceRun`, `GtmPricingExperimentSnapshot`
- [x] `backend/app/core/config.py` — `GTM_PHASE`
- [x] `backend/app/api/v1/gtm.py` + 라우터 등록
- [x] `backend/tests/test_gtm_facade.py`

---

## 6. 변경 이력 (수기)

| 날짜 | 브랜치 | 변경 요약 |
|------|--------|-----------|
| 2026-05-13 | — | 레지스트리 최초 작성 |
| 2026-05-23 | `feature/smartinspect-gtm-phased-ops` | `files (17).zip` → `docs/smartinspect-files17/` 반영 |

---

**다음 작업**: 로컬에만 있는 브랜치는 `git merge-base` / PR 목록과 대조해 표를 채우고, 원격 전용 브랜치는 fetch 후 동기화하세요.
