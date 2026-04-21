# Release QA Gate

## Gate Checklist
- [ ] P0 결함 0건
- [ ] 미해결 P1 결함은 예외 승인 문서 존재
- [ ] 핵심 회귀 세트 100% 통과
- [ ] 경계조건 필수 세트 통과
- [ ] API contract 검증 통과
- [ ] 문서(요구사항/테스트결과/결함현황) 최신화

## Approval Roles
- QA Lead: 게이트 승인/보류
- Dev Lead: 수정 완료 확인
- Product Owner: 예외 승인 결정

## Gate Decision
- `PASS`: 배포 가능
- `HOLD`: 결함 수정 후 재검증
- `PASS WITH EXCEPTION`: 승인된 예외와 함께 제한 배포
