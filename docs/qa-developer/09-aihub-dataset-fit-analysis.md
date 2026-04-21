# AIHub Dataset Fit Analysis (Edge Observer)

## 목적
요청하신 AIHub 후보 데이터셋을 Edge Observer 목적(실험/장비 관측, 이벤트 추출, 자동 문서화) 기준으로 선별하고, 사용 가능 영역/장단점/리스크를 정리한다.

## 핵심 결론
- Edge Observer MVP에는 **비전 데이터(이미지/비디오)**가 우선순위가 높다.
- 대화 오디오/텍스트 데이터는 2~3단계(보고서 자연어화, 운영자 대화형 QA 보조)에 유효하다.
- 즉시 활용 1순위: X-ray 결함 이미지, 영상 분석 데이터셋.

## 데이터셋별 평가

### A. 한국어 일상대화 음성 (6,000시간, WAV+JSON)
- 적합도: 중간
- 사용 가능 부분:
  - 음성 전사 파이프라인 성능 검증
  - 음성 기반 운영자 메모 입력 실험
- 장점:
  - 대규모 음성 데이터로 STT/노이즈 강건성 실험 가능
- 단점:
  - 장비 관측 비전 이벤트와 직접 정합이 약함
  - 도메인 용어 미스매치 가능

### B. 대화 특성 분류 텍스트 (세션/발화/페르소나)
- 적합도: 중간-하
- 사용 가능 부분:
  - 자동 보고서 톤/스타일 제어 실험
  - 운영자-시스템 대화 UX 프로토타이핑
- 장점:
  - 대화 구조 데이터가 풍부
- 단점:
  - 계측값/이벤트 중심 도메인 QA에는 직접적이지 않음

### C. 텍스트 카테고리 분류 (1,897,170건)
- 적합도: 중간
- 사용 가능 부분:
  - 이벤트 로그 카테고리 자동 태깅 모델 baseline
- 장점:
  - 대량 분류 데이터로 경량 분류기 구축 용이
- 단점:
  - 실험장비 특화 라벨이 아니므로 도메인 튜닝 필요

### D. 헬스케어 질의응답 텍스트
- 적합도: 낮음(일반 Edge Observer 기준), 특정 의료 장비 프로젝트면 중간
- 사용 가능 부분:
  - 의료 도메인 확장 시 RAG 질의응답 검증
- 장점:
  - 고품질 전문가 기반 QA 데이터
- 단점:
  - 일반 실험/산업 장비 관측 목적과 도메인 괴리
  - 규제/책임 리스크 고려 필요

### E. 다국어 일상대화 음성+번역
- 적합도: 중간
- 사용 가능 부분:
  - 다국어 음성 UI, 현장 통역 보조 기능
- 장점:
  - STT+번역 파이프라인 통합 실험 가능
- 단점:
  - 비전 이벤트 추출 직접 성능에는 영향 제한

### F. 비파괴(X-ray) 항공기 부품 결함 이미지 (52,442장)
- 적합도: 높음(비전 결함 탐지 트랙)
- 사용 가능 부분:
  - 결함 탐지 파이프라인 baseline
  - ROI/박스/세그멘테이션 처리 정확도 검증
- 장점:
  - 이미지+라벨 품질과 구조가 명확
- 단점:
  - 일반 카메라 기반 실험 관측 영상과 도메인 차이 존재
  - 국방/안심구역 이용 조건 확인 필요

### G. 무인점포 영상분석 비디오 (MP4, bbox/keypoint)
- 적합도: 높음(이벤트 기반 영상 파이프라인 트랙)
- 사용 가능 부분:
  - 프레임 샘플링/이벤트 트리거/추적 테스트
  - 키포인트 기반 경량 이벤트 검출 실험
- 장점:
  - 동영상 시퀀스 기반으로 이벤트 엔진 검증에 유리
- 단점:
  - 장비 디스플레이/계측기 특화 데이터는 아님

## 추천 사용 전략 (MVP 기준)
- Track 1 (필수): F + G 중심으로 이벤트 기반 비전 파이프라인 검증
- Track 2 (선택): C로 이벤트 카테고리 자동 분류 baseline
- Track 3 (후순위): A/E로 음성 메모-전사-리포트 보조
- Track 4 (조건부): D는 의료 특화 확장시에만 제한 적용

## 라이선스/접근 리스크 체크
- 데이터 이용신청, 사용 조건, 반출/보안 제한을 먼저 확정
- 안심구역/국방 데이터는 접근 및 배포 조건을 개발 계획에 반영

## 데이터 소스
- [일상대화 음성 (71632)](https://aihub.or.kr/aihubdata/data/view.do?currMenu=115&topMenu=100&searchKeyword=%EC%9D%BC%EC%83%81%EB%8C%80%ED%99%94&aihubDataSe=data&dataSetSn=71632)
- [대화 특성 분류 텍스트 (71302)](https://aihub.or.kr/aihubdata/data/view.do?currMenu=115&topMenu=100&searchKeyword=%EC%9D%BC%EC%83%81%EB%8C%80%ED%99%94&aihubDataSe=data&dataSetSn=71302)
- [텍스트 카테고리 분류 (71343)](https://aihub.or.kr/aihubdata/data/view.do?currMenu=115&topMenu=100&searchKeyword=%EC%9D%BC%EC%83%81%EB%8C%80%ED%99%94&aihubDataSe=data&dataSetSn=71343)
- [헬스케어 질의응답 (71875)](https://aihub.or.kr/aihubdata/data/view.do?currMenu=115&topMenu=100&aihubDataSe=data&dataSetSn=71875)
- [다국어 음성 전사/번역 (71686)](https://aihub.or.kr/aihubdata/data/view.do?currMenu=115&topMenu=100&searchKeyword=%EC%9D%BC%EC%83%81%EB%8C%80%ED%99%94&aihubDataSe=data&dataSetSn=71686)
- [비파괴 X-ray 결함 데이터 (71867)](https://aihub.or.kr/aihubdata/data/view.do?currMenu=115&topMenu=100&aihubDataSe=data&dataSetSn=71867)
- [무인점포 영상분석 데이터 (71550)](https://aihub.or.kr/aihubdata/data/view.do?currMenu=115&topMenu=100&aihubDataSe=data&dataSetSn=71550)
