# SmartInspect GTM 업무지시서 · 구현 계획

**브랜치**: `feature/smartinspect-gtm-phased-ops` (베이스: `feature/smartinspect-files-15-cherrypick` 문서 커밋 + 통합 백엔드 스택)  
**브랜치 추적**: [`BRANCH_REGISTRY.md`](BRANCH_REGISTRY.md) 에 계획·실행·문서·구현 목록을 기록합니다.  
**목표**: M2–M6 운영 가이드의 **영업 자동화(이메일 시퀀스)** · **가격 실험 프리뷰**를 단계적으로 스케일할 수 있는 코드로 고정한다.

---

## 1. 산출물 요약

| 단계 | 산출 | 완료 기준 |
|------|------|-----------|
| 초기 (early) | API만으로 시퀀스·가격 **프리뷰** | `POST /api/v1/gtm/*` 200, DB 쓰기 없음 |
| 중기 (mid) | 프리뷰 시 **감사/분석용 스냅샷**을 DB에 적재 | SQLite `gtm_*` 테이블에 row 생성 |
| 말기 (late) | 발송 큐 연동 **훅** (현재는 로그 스텁) | `GTM_PHASE=late` 시 디스패치 훅 호출 로그 |

---

## 2. 파일별 상세 (역할 · 의존성)

### 2.1 설정

| 파일 | 역할 |
|------|------|
| `backend/app/core/config.py` | `gtm_phase: Literal["early","mid","late"]` — 환경 변수 `GTM_PHASE`로 전환 |

### 2.2 도메인 패키지 `backend/app/gtm/`

| 파일 | 역할 |
|------|------|
| `gtm/__init__.py` | 패키지 export (`GtmFacade`) |
| `gtm/contracts.py` | `Protocol` — 나중에 외부 CRM/메일 SaaS 어댑터로 교체 가능한 경계 |
| `gtm/facade.py` | **유스케이스 진입점** — phase에 따라 early/mid/late 조합 호출 (라우트는 얇게 유지) |
| `gtm/early/email_sequences.py` | 시퀀스 정의 + `EmailSequencePreviewItem` 리스트 생성 (순수 함수) |
| `gtm/early/pricing.py` | 변형별 전환율 가정 + MRR/고객 수 추정 (순수 함수) |
| `gtm/mid/records.py` | SQLAlchemy `Session`으로 `GtmEmailSequenceRun` / `GtmPricingExperimentSnapshot` insert |
| `gtm/late/hooks.py` | `late`일 때만 호출: Celery/SendGrid 연결 전 **로깅 스텁** |

### 2.3 API · 스키마 · DB

| 파일 | 역할 |
|------|------|
| `backend/app/schemas/gtm.py` | 요청/응답 Pydantic 스키마 (OpenAPI 계약) |
| `backend/app/api/v1/gtm.py` | `Depends(get_db)` + `GtmFacade` 위임 |
| `backend/app/db/models.py` | GTM 전용 테이블 2종 (중기 이상에서 사용) |
| `backend/app/api/v1/__init__.py` | `/gtm` 라우터 마운트 |

### 2.4 문서

| 파일 | 역할 |
|------|------|
| `docs/smartinspect-month2-6-operations-guide.md` | M2–M6 운영 + OKR 1페이지 |
| `docs/plans/SMARTINSPECT_GTM_WORK_ORDER.md` | 본 업무지시서 |

---

## 3. 단계별 확장 가이드 (업무 지시)

### 초기 (early) — 지금 당장

- [x] `GTM_PHASE` 미설정 또는 `early`
- [x] 프리뷰 API만 사용; 운영자는 Swagger로 검증
- [ ] CRM에는 수동 복사 (다음 스프린트: webhook)

### 중기 (mid)

- [ ] `GTM_PHASE=mid` 로 배포
- [ ] `init_db()` 로 테이블 생성 확인
- [ ] BI: `gtm_pricing_experiment_snapshots` 집계 쿼리 작성
- [ ] 이메일은 여전히 외부 도구 — DB는 **감사 추적**용

### 말기 (late)

- [ ] `gtm/late/hooks.py`를 실제 `OutboundEmailPort` 구현체로 교체 (SendGrid/Mailchimp)
- [ ] `Celery` / Cloud Tasks로 `scheduled_at` 소비
- [ ] 멱등 키·재시도·DLQ 정책 문서화

---

## 4. 리스크 · 제약

- 전환율·MRR 숫자는 **가정**이므로 투자/대외 자료에는 “모델” 표기.
- `late` 디스패치는 프로덕션 전 **스팸·동의(Opt-in)** 법무 검토 필수.

---

## 5. 검증 명령 (개발자)

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest ..\backend\tests\test_gtm_facade.py -v
$env:GTM_PHASE="mid"
..\.venv\Scripts\python.exe -c "from app.main import app; print('ok', app.title)"
```

---

**작성**: 계획서에 맞춘 구현은 `backend/app/gtm/` 단일 진입(`GtmFacade`)으로 유지하고, 라우트·ORM·외부 발송은 각각 교체 가능하게 분리한다.
