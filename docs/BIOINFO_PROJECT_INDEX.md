# Bioinformatics 실전 인덱스 (사용자 제공 파일 기준)

## 목표
- 제공된 노트북/데이터를 주제별로 재구성해 실전 학습 경로를 만든다.
- 통계 + 코드(Python/R) 관점에서 재현 가능한 분석 흐름을 정리한다.
- 분류, 군집, 차등발현, 서열정렬, 구조예측 문제를 하나의 로드맵으로 통합한다.

## 데이터/노트북 인벤토리
- `bioinformatics-project-1-promoter-or-not.ipynb`: 프로모터 분류 (SVM, PCA)
- `bioinformatics-project-2-gene-expression.ipynb` + `Spellman.csv`: 유전자 발현 AE/군집
- `rna-seq-data-differential-expression-analysis.ipynb` + `fibrosis_smoc2_rawcounts.csv.zip`: RNA-seq 차등발현
- `getting-started-with-biopython.ipynb`: Biopython 입문(Seq/SeqIO/번역/GC)
- `magic-bioinformatics-data-inside-us.ipynb`: 서열 정렬/계통/k-mer 탐색
- `secondary-structure-prediction-with-keras.ipynb` + `2018-06-06-pdb-intersect-pisces.csv.zip`: 단백질 2차 구조 예측
- `bioinformatics-protein-dataset-analysis.ipynb`: 단백질 특성 EDA/모델링

## 권장 실행 순서
1. Biopython 기초
2. 프로모터 분류
3. 유전자 발현 AE + 군집
4. RNA-seq 차등발현
5. 단백질 데이터 EDA
6. 2차 구조 예측
7. 통합 보고서 작성

## 산출물
- 분석 노트북 1개: `BIOINFO_PRACTICAL_WORKBOOK.ipynb`
- 요약 문서 1개: `BIOINFO_5PAGE_SUMMARY.md`
