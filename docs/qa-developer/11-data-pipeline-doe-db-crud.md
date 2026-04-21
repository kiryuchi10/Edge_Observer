# Data Pipeline, DOE, Statistical Validation, DB CRUD

## 1) End-to-End Data Pipeline

### Stage A: Ingestion
- 입력:
  - video/image/audio/text + annotation metadata
- 출력:
  - `raw_ingest` 레코드 (append-only)

### Stage B: Cleaning
- 중복 제거, 결측값 처리, 포맷 정규화
- 라벨/시간/좌표 필드 표준화

### Stage C: Preprocessing
- 비전: frame sampling, ROI crop, resize
- 텍스트: normalization, token stats
- 오디오: duration/noise/transcript alignment

### Stage D: Feature Extraction
- 비전: bbox size, motion score, confidence
- 텍스트: class probs, keyword tags
- 오디오: speech rate, confidence

### Stage E: Post-processing
- 이벤트 스코어링, 임계값 적용, 중복 이벤트 병합

### Stage F: Storage + Retrieval
- raw/feature/metric/event/extraction 결과를 분리 저장
- 보고서/대시보드/검색 모듈에서 조회

## 2) Data Quality and Statistical Validation

### 필수 품질 지표
- completeness (결측률)
- consistency (스키마 일관성)
- timeliness (지연/누락)
- uniqueness (중복률)
- label validity (라벨 유효성)

### 통계 검증
- class imbalance 확인 (카이제곱/비율 비교)
- 분포 안정성 확인 (PSI/KS)
- 신뢰구간(95%) 기반 주요 메트릭 리포트
- A/B test:
  - A: 기존 규칙/모델
  - B: 신규 규칙/모델
  - 메트릭: precision/recall/latency/failure rate

## 3) DOE(실험계획법) 적용

### 목적
경량 파이프라인에서 정확도/지연/비용 trade-off의 허용 범위(acceptable range) 설정.

### 요인(Factors) 예시
- FPS: 1 / 2 / 4
- ROI 수: 1 / 3 / 5
- 임계값: low / mid / high
- 해상도: 480p / 720p

### 반응(Response) 예시
- 이벤트 검출 F1
- 평균 처리 지연(ms)
- CPU 사용률(%)
- false positive rate

### 산출물
- 요인별 주효과/교호작용 분석
- 운영 권장 파라미터 범위
- 안전 범위 초과시 fallback 정책

## 4) Database Schema and CRUD Boundary

### 핵심 테이블
- `raw_ingest`
- `feature_store`
- `metric_store`
- `session`
- `event_record`
- `snapshot`
- `extraction_result`

### CRUD 원칙
- Raw는 append-only (update/delete 금지)
- Feature/Metric은 버전 필드로 관리
- Event/Extraction은 audit trail 필수
- API는 서비스 레이어를 통해서만 DB 접근

### API 예시 흐름
1. `POST /v1/sessions/start` -> session create
2. `POST /v1/events` -> event create
3. `POST /v1/extractions` -> extraction create
4. `GET /v1/sessions/{id}` -> 통합 조회
5. `PATCH /v1/events/{id}` -> 제한적 정정(감사 로그 포함)

## 5) QA 체크포인트
- 스키마 mismatch 탐지 자동화
- 경계값 입력에서 CRUD 실패 여부
- 통계 리포트 생성 성공/실패 감시
- 문서(페이지/섹션/프레임 캡처)와 DB 참조키 정합성 검증
