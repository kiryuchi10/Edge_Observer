# ZIP Apps 브랜치 계획 — `feature/zip-apps-webcam3d-stitch-mcp`

## 목표

Downloads ZIP 4종을 **한 브랜치**에서 추적·통합하고, Webcam3D Reconstruction Studio 로드맵(Epic A–L)을 단계적으로 구현합니다.

## ZIP → 코드 매핑

| ZIP | 통합 경로 |
|-----|-----------|
| Multi-Depth-Multi-Camera-Stitching | `vendor/multi-camera-stitching/`, `apps/edge-agent` `/v1/vision/stitch/pair` |
| webcam3d-mcp-dashboard | `apps/webcam3d-backend`, `frontend/webcam3d-dashboard`, `apps/webcam3d-mcp-server` |
| webcam3d-extended | `scripts/blender_cleanup.py`, ZIP download UI, `imports/zip-sources/webcam3d-extended/` |
| StabStitch2 | `imports/zip-sources/stabstitch2/` (향후 bridge) |

## 구현 우선순위 (사용자 로드맵 반영)

### 1차 MVP (이 브랜치 기준선)

- [x] 3-column Dashboard + Zustand + Log/Metrics
- [x] WebcamRecorder + Upload
- [x] MCP `make circle|cube|cylinder|sphere|ring`
- [x] MeshViewer3D (OBJ/STL)
- [x] Frame extract + reconstruct (Open3D)
- [x] ZIP mesh download
- [x] Blender cleanup script

### 2차

- [ ] WebSocket progress (`routes_websocket`)
- [ ] Feature match preview panel (SIFT/ORB + RANSAC)
- [ ] Validation grade A–D
- [ ] InstructionPanel beginner copy

### 3차 AI/ML

- [ ] YOLO-seg / Mask R-CNN mask pipeline
- [ ] MiDaS depth → dense point cloud
- [ ] StabStitch2 video stitch bridge

### 4차 CAD

- [ ] FreeCAD STEP export script
- [ ] NURBS limitations doc

## Epic별 알고리즘·수학 (Cursor용 요약)

| Epic | 수학/알고리즘 | ML 옵션 |
|------|-------------|---------|
| B Frames | Laplacian blur score, histogram dedup | — |
| C Match | Descriptor distance, Lowe ratio, epipolar \(x_2^T E x_1 = 0\), RANSAC | SuperPoint, LightGlue |
| D Pose | \(s [u,v,1]^T = K [R|t] [X,Y,Z,1]^T\), Essential matrix | ArUco scale |
| E Point cloud | Triangulation, homogeneous divide by \(w\) | — |
| F Mesh | Poisson \(\nabla \chi \approx V\), decimation | — |
| H MCP | Parametric circle/sphere/cylinder equations | LLM → JSON command |
| I Seg | Pixel mask \(I' = I \odot M\) | YOLO-seg, SAM |
| J Depth | \(X = d K^{-1}[u,v,1]^T\) | MiDaS, ZoeDepth |
| K Validation | Reprojection \(\|x - \pi(PX)\|\) | — |

## 실행

```powershell
.\scripts\start_zip_apps_stack.ps1 -OpenBrowser
```

## 하위 브랜치 (권장)

`feature/dashboard-state-ui` → `feature/mcp-command-primitives` → `feature/sparse-reconstruction` → …

## 실패 모드 UX

| 증상 | UI 메시지 |
|------|-----------|
| inlier ratio < 0.3 | 조명·속도·SIFT 모드 안내 |
| point_count < 500 | 더 많은 각도 촬영 |
| monocular scale | ArUco 마커 안내 |
