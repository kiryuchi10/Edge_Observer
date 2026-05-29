# Vision3D Cursor Composer 프롬프트

Composer(`Ctrl+I`)에 블록 단위로 붙여 넣어 구현을 확장합니다.

| 파일 | 설명 | 프롬프트 수 |
|------|------|-------------|
| [VISION3D_CURSOR_PROMPTS.md](./VISION3D_CURSOR_PROMPTS.md) | v1 — 파일 단위 상세 스캐폴드 (웹캠, YOLO/SAM2, API 라우트 등) | 28 |
| [VISION3D_CURSOR_PROMPTS_V2.md](./VISION3D_CURSOR_PROMPTS_V2.md) | **v2 권장** — Camera → 2D Stitch → 3D → Blender/Figma MCP → Dashboard | 11 |

## v2 모듈 → Edge Reader 매핑

| v2 | 대상 (프롬프트) | Edge Reader에 이미 있는 것 |
|----|-----------------|---------------------------|
| 01 | `backend/app/core/config.py` | `backend/app/core/settings.py`, zip `imports/zip-sources/neuralrecon_webcam/.../config.py` |
| 02 | `webcam_service.py` | zip 참조 + stub `backend/app/services/neuralrecon_webcam_sessions.py` |
| 03 | 2D stitching | `apps/edge-agent/.../mesh_stitch.py`, `backend/app/api/v1/video_stitch.py` |
| 04 | `reconstruction_worker.py` | zip 참조 + `backend/app/api/neuralrecon_jobs.py`, `reconstruction_job_store.py` |
| 05–06 | Blender MCP + addon | `backend/app/api/v1/mcp_bridge.py` (플랫폼 MCP), `apps/webcam3d-mcp-server/` |
| 07 | Figma MCP | 동일 MCP 스택; v2로 `mcp_servers/figma_mcp.py` 추가 가능 |
| 08 | React dashboard | `frontend/webcam3d-dashboard/`, `frontend/kpi-dashboard/`, reference HTML under `frontend/reference-dashboards/` |
| 09–10 | Demo / LinkedIn assets | `scripts/demonstrate_all_features.ps1`, `docs/architecture/` |
| 11 | `mcp_servers/*.json` | 통합 API `http://127.0.0.1:8000`, `/api/v1/mcp/capabilities` |

## 사용 순서 (v2)

1. **01** 설정 → 통합 백엔드 `.env` / `settings`와 맞추기  
2. **02–04** 캡처·스티치·재구성 → zip + 기존 Vision3D 라우트에 병합  
3. **05–07** MCP → Cursor/Claude Desktop에 `mcp_servers/` 등록  
4. **08** UI → Vite 앱 또는 reference HTML  
5. **09–11** 데모 데이터·MCP 설정

관련 통합 문서: [NEURALRECON_WEBCAM3D_INTEGRATION.md](../NEURALRECON_WEBCAM3D_INTEGRATION.md)
