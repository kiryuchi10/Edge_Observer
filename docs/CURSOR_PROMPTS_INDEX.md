# Cursor / Claude 프롬프트 패키지 인덱스

로컬 다운로드본을 저장소에 통합했습니다.

## 통합 완료본 위치

| 자료 | 경로 |
|------|------|
| 프롬프트 팩 (ZIP 내용 전개) | `docs/cursor-prompt-pack/edge_reader_prompt_pack/` |
| 완전 구현 가이드 (마스터 문서) | `docs/EDGE_READER_COMPLETE_CODEBASE.md` |

## 프롬프트 팩 폴더 구조

| 순서 | 폴더 | 파일 |
|------|------|------|
| 00 | `00_master/` | `PROJECT_CONTEXT.md`, `IMPLEMENTATION_ORDER.md` |
| 01 | `01_cursor/` | `CURSOR_MASTER_PROMPT.md` |
| 02 | `02_claude/` | `CLAUDE_IMPLEMENTATION_PROMPT.md` |
| 03 | `03_frontend/` | `FRONTEND_CURSOR_PROMPT.md` |
| 04 | `04_backend/` | `BACKEND_FASTAPI_PROMPT.md` |
| 05 | `05_mcp_integration/` | `MCP_INTEGRATION_PROMPT.md` |
| 06 | `06_database/` | `DATABASE_SCHEMA_PROMPT.md` |
| 07 | `07_devops_cicd/` | `CICD_PROMPT.md` |
| 08 | `08_docker_ubuntu/` | `DOCKER_UBUNTU_PROMPT.md` |
| 09 | `09_testing_validation/` | `TESTING_PROMPT.md`, `VALIDATION_MATRIX.md` |
| 10 | `10_hardware_edge_mcu/` | `HARDWARE_DEPLOYMENT_PROMPT.md` |
| 11 | `11_docs_sop/` | `SOP_PROMPT.md` |
| 12 | `12_copy_paste_prompts/` | `ONE_SHOT_FULL_IMPLEMENTATION_PROMPT.md` |

팩 전체 설명: `docs/cursor-prompt-pack/edge_reader_prompt_pack/README.md`

## 권장 사용 순서

1. `00_master/IMPLEMENTATION_ORDER.md`로 구현 순서 확인
2. `EDGE_READER_COMPLETE_CODEBASE.md`로 타깃 디렉터리·스키마·코드 스니펫 매핑
3. 영역별로 `01_cursor` → `04_backend` → `03_frontend` … 순으로 Cursor에 붙여넣기
4. 원샷이 필요하면 `12_copy_paste_prompts/ONE_SHOT_FULL_IMPLEMENTATION_PROMPT.md`

## 원본 ZIP (참고)

- `Downloads/edge_reader_claude_cursor_prompt_pack.zip` — 내용은 위 `cursor-prompt-pack`과 동일
