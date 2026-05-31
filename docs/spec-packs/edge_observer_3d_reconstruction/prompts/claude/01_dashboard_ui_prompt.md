# Claude Prompt — Build Frontend Dashboard UI

You are building the React dashboard for `Edge Observer 3D: Selected Object Reconstruction Workbench`.

Create branch:

```bash
git checkout develop
git pull
git checkout -b feature/selected-object-3d-dashboard
```

## Product goal
The user must be able to open a webcam stream, see segmentation masks, click/select an object or face, track that selected target through frames, run reconstruction, inspect hidden pipeline states, view mesh QA, and export to Blender.

## Build pages

1. Overview
2. Live Select
3. Reconstruction Lab
4. Surface Atlas
5. Mesh QA
6. Blender Export
7. Pipeline Debug
8. Sessions
9. Artifacts
10. Prompt Center

## Build global components

- AppShell
- GlobalSearch
- CommandPalette
- OpsChatAssistant
- LiveCameraPanel
- SegmentationOverlay
- TargetSelectionPanel
- FrameQualityPanel
- StageTimeline
- MeshViewer
- MeshQualityPanel
- LogViewer
- ApiEndpointMap

## UX requirements

- 12-grid industrial console layout.
- Dark UI suitable for machine vision operations.
- Search bar must find hidden modules and pages.
- Ctrl/Cmd+K command palette must expose hidden operations.
- Chat assistant must give mock explanations for common failures.
- Live Select must show clickable masks and selected target details.
- Pipeline Debug must reveal internal states normally hidden from users.
- Mesh QA must load demo fixture metadata if API is not connected.

## Mock data
Create mock data for:

- frames
- segmentation masks
- targets
- reconstruction sessions
- mesh artifacts
- pipeline events
- Blender status

## API integration
Create service files but allow mock fallback:

- `frameApi.ts`
- `segmentationApi.ts`
- `selectionApi.ts`
- `reconstructionApi.ts`
- `meshApi.ts`
- `blenderApi.ts`
- `websocketClient.ts`

## Commit

```bash
git add frontend apps docs
git commit -m "feat: add selected-object 3D reconstruction dashboard"
git push origin feature/selected-object-3d-dashboard
```
