# Test Strategy

## Test Layers
- Unit: 서비스/유틸/규칙 함수 단위
- Integration: API-서비스-저장소 연결
- E2E-lite: 세션 시작부터 리포트 생성까지 핵심 흐름
- Edge scenario: 카메라 입력 실패, 네트워크 단절, 재시작 복구

## Test Types
- Functional test
- Contract test (Pydantic/API schema)
- Regression test
- Boundary/negative test

## Prioritization
- P0: 데이터 손실/세션 중단/치명적 동작 오류
- P1: 핵심 사용자 플로우 실패
- P2: UX/로그/부가 기능 이슈

## Entry Criteria
- 요구사항/스키마 확정
- 테스트 데이터 준비
- 실행 환경 준비(로컬/CI)

## Exit Criteria
- P0/P1 결함 처리 기준 만족
- 핵심 회귀 세트 통과
- 주간 QA 리포트 업데이트 완료
