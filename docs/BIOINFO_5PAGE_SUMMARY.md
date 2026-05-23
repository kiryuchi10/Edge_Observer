# Bioinformatics 5페이지 요약

## 1페이지 - 문제 유형 맵
- **분류**: 프로모터 여부 예측 (`project-1`)
- **군집**: 유전자 발현 latent space 클러스터링 (`project-2`, `Spellman.csv`)
- **차등발현**: 질환군/대조군 DE 분석 (`rna-seq`, `fibrosis_smoc2_rawcounts.csv.zip`)
- **서열 분석**: alignment, GC, translation (`Biopython`, `magic-*`)
- **구조 예측**: 단백질 2차 구조 태깅 (`secondary-structure-*`, PISCES zip)

## 2페이지 - 아키텍처 (What / Why / How / Next)
- **What**: 다종 생물정보학 과제를 공통 파이프라인으로 통합
- **Why**: 개별 노트북 단편 학습을 실전형 프로젝트로 전환
- **How**: Raw Data -> Feature -> Metrics -> Decision 계층 유지
- **Next**: 모델 성능 비교표 + 통합 리포트 자동화

## 3페이지 - 통계/검증 핵심
- 분류: Accuracy, Precision, Recall, F1, ROC-AUC
- 군집: DBI, Silhouette
- 차등발현: log2FC, adjusted p-value(FDR)
- 구조예측: Q3 accuracy
- 공통: train/val/test 분리와 seed 고정 필수

## 4페이지 - 코드 실행 전략
- 노트북 경로 의존성(`/kaggle/input`)을 로컬 경로로 치환
- 압축 데이터(`.zip`)는 세션 시작 시 자동 해제
- 대용량 파일은 샘플링 모드와 전체 모드 분리
- 결과는 `tables/`, `figures/`, `models/`로 분리 저장

## 5페이지 - 실전 체크리스트
- 데이터 정합성: 컬럼/결측/중복/타입 점검
- 통계적 타당성: 가설, 검정, 다중검정 보정 확인
- 모델 재현성: 환경, 버전, 시드, 실행 로그 기록
- 해석 가능성: feature importance 또는 생물학적 해석 포함
- 보고 완성도: 목표/방법/결과/한계/다음 단계 정리
