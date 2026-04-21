# QA Scope Checklist

## In Scope
- Edge agent runtime
- API contracts (request/response/schema)
- Session/Event/Snapshot 저장 흐름
- Offline queue/sync 재시도 로직
- Markdown/JSON 보고서 생성

## Out of Scope (기본)
- 대규모 부하 테스트 (별도 성능 계획 필요)
- 생산 장비 실시간 제어 안전성 인증

## Basic QA Checklist
- [ ] 기능 요구사항 대비 테스트 항목 매핑 완료
- [ ] 정상/오류/예외 시나리오 정의 완료
- [ ] 경계조건 목록 작성 완료
- [ ] API 스키마 검증 케이스 작성 완료
- [ ] 데이터 무결성 검증 케이스 작성 완료
- [ ] 로그/에러코드 검증 항목 포함
- [ ] 문서 업데이트(변경 이력 포함) 완료

## Definition of Done (QA)
- [ ] Critical 결함 0건
- [ ] High 결함은 승인된 예외 없으면 0건
- [ ] 회귀 테스트 통과
- [ ] 릴리즈 QA 게이트 승인
