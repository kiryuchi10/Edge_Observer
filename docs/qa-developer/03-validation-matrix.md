# Validation Matrix

## Matrix Template
| Module | Requirement ID | Test Case ID | Input | Expected | Result | Owner | Evidence |
|---|---|---|---|---|---|---|---|
| edge-agent/session | FR-5 | TC-SESSION-001 | start session | session created | TBD | QA | link |
| event-engine/rules | FR-3 | TC-EVENT-003 | threshold crossing | event recorded | TBD | QA | link |
| doc-generator | FR-7 | TC-DOC-002 | session end | md/json generated | TBD | QA | link |
| sync queue | FR-9 | TC-SYNC-004 | network restore | queued items uploaded | TBD | QA | link |

## Rules
- 모든 FR은 최소 1개 테스트 케이스와 연결
- 실패 케이스는 결함 ID를 Evidence에 기록
- Result는 `Pass/Fail/Blocked` 중 하나로 표준화
