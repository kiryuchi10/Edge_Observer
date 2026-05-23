# SmartInspect — Figma / Blender / MCP 통합

원본: 사용자 제공 가이드 + `Downloads` zip (있을 경우).

| 문서 | 용도 |
|------|------|
| [SMARTINSPECT_MCP_FIGMA_BLENDER.md](./SMARTINSPECT_MCP_FIGMA_BLENDER.md) | MCP 개념, `.env`, Figma/Blender 도구, Docker, 체크리스트 |
| [../plans/SMARTINSPECT_MCP_WORK_ORDER.md](../plans/SMARTINSPECT_MCP_WORK_ORDER.md) | 초기·중기·말기 구현 업무지시 |

## 코드 (저장소)

- `backend/app/mcp/` — JSON-RPC 스타일 MCP 레지스트리·핸들러
- `backend/app/api/v1/mcp.py` — `POST /api/v1/mcp`, `GET /api/v1/mcp/capabilities`
- `backend/app/core/config.py` — `MCP_PHASE`, Figma/Blender 선택 env

## 관련

- [files (15) 실시간 비전](../smartinspect-files15/README.md)
- [files (17) 다음 단계](../smartinspect-files17/README.md)
- [GTM 단계형 구현](../plans/SMARTINSPECT_GTM_WORK_ORDER.md)
