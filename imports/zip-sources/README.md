# ZIP 소스 앱 레지스트리

Downloads에서 가져온 4개 ZIP의 **원본 스냅샷**과 **edge_reader 통합 앱** 매핑입니다.

| ZIP 파일 | `imports/zip-sources/` | 통합 앱 (실행) | 포트 | 역할 |
|----------|------------------------|----------------|------|------|
| `Multi-Depth-Multi-Camera-Stitching-main.zip` | `multi-camera-stitching/` | `vendor/multi-camera-stitching/` + `apps/edge-agent` | 8020 | SIFT 파노라마 2D 스티칭 |
| `webcam3d-stitch-mesh-mcp-dashboard.zip` | `webcam3d-mcp/` | `apps/webcam3d-backend` + `frontend/webcam3d-dashboard` + `apps/webcam3d-mcp-server` | 8010 / 5173 | MCP 명령 3D + 대시보드 |
| `webcam3d-stitch-mesh-extended.zip` | `webcam3d-extended/` | 위와 동일 (ZIP 다운로드·Blender 스크립트 반영) | 8010 / 5173 | extended 보일러플레이트 |
| `StabStitch2-main.zip` | `stabstitch2/` | (참조만) 향후 `apps/stabstitch2-bridge` | TBD | 딥러닝 비디오 스티칭 (TPS/DLT) |

## 실행 (통합)

```powershell
cd C:\Users\user\Documents\GitHub\edge_reader
.\scripts\start_zip_apps_stack.ps1 -OpenBrowser
```

| URL | 설명 |
|-----|------|
| http://127.0.0.1:5173/ | Webcam3D 대시보드 (MCP + mesh) |
| http://127.0.0.1:8010/docs | Webcam3D API |
| http://127.0.0.1:8020/docs | edge-agent vision + panorama stitch |
| http://127.0.0.1:5180/webcam-vision | KPI 실시간 웹캠 (legacy) |
| http://127.0.0.1:8000/docs | 통합 SmartInspect 백엔드 |

## 브랜치

`feature/zip-apps-webcam3d-stitch-mcp`

## Epic → Cursor 프롬프트 (요약)

상세 Cursor 프롬프트·수학·알고리즘 목록은 사용자 제공 **Webcam3D Reconstruction Studio** 계획을 따릅니다.

| Epic | 핵심 알고리즘 | AI/ML (선택) |
|------|---------------|--------------|
| A Dashboard UX | Zustand, status machine | — |
| B Webcam/Upload | MediaRecorder, OpenCV frames, Laplacian blur | — |
| C Feature match | SIFT/ORB, Lowe ratio, RANSAC, Essential matrix | SuperPoint/LightGlue |
| D Pose | recoverPose, PnP, ArUco | — |
| E Point cloud | Triangulation, voxel filter, normals | — |
| F Mesh | Poisson, decimation, OBJ/STL/ZIP | — |
| G Three.js | OBJ/STL loader, Box3 fit | — |
| H MCP commands | regex parser, Open3D primitives | LLM → tool call |
| I Segmentation | mask on features | YOLO-seg, Mask R-CNN, SAM |
| J Depth | back-projection | MiDaS, ZoeDepth |
| K Validation | inlier ratio, reprojection error | — |
| L CAD export | Blender cleanup, FreeCAD STEP | — |

## 다음 Git 브랜치 (권장)

```
feature/dashboard-state-ui
feature/webcam-upload-frame-extraction
feature/mcp-command-primitives
feature/threejs-mesh-viewer
feature/sparse-reconstruction
feature/mesh-export-download
feature/websocket-progress
feature/validation-score
feature/ai-segmentation
feature/depth-reconstruction
feature/stabstitch2-video-stitch-bridge
```
