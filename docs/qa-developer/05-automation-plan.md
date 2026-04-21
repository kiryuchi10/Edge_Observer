# QA Automation Plan

## Automation Scope
- API contract validation
- 핵심 회귀 시나리오
- 경계조건 파라미터 테스트
- 문서 생성 결과 스냅샷 비교

## Pipeline Stages
1. Lint + static checks
2. Unit tests
3. Integration tests
4. Boundary suite
5. Report artifact publish

## Target Metrics
- 회귀 테스트 자동화율 80%+
- 경계조건 케이스 자동화율 60%+
- CI 실패 원인 분류 100%

## Tooling Baseline
- Python test runner (pytest)
- API schema assertion
- artifact export (test report, coverage)

## Rollout Plan
- Week 1: P0 시나리오 자동화
- Week 2: 경계조건 기본 세트 자동화
- Week 3: 오프라인/재시도 시나리오 자동화
- Week 4: 릴리즈 게이트 연동
