# 03 Frontend Dashboard Detailed Specification

## Dashboard objective
Build a full operator dashboard that exposes not only the final reconstruction, but also hidden pipeline stages: frame quality, segmentation masks, selected object tracks, pose confidence, stitching decisions, mesh filtering decisions, and Blender export status.

## Page map

```text
/
├─ Overview
├─ Live Select
├─ Reconstruction Lab
├─ Surface Atlas
├─ Mesh QA
├─ Blender Export
├─ Pipeline Debug
├─ Sessions
├─ Artifacts
├─ Settings
└─ Help / Prompt Center
```

## Required global UX components

### AppShell
- Left sidebar with all pages.
- Top bar with system status.
- Global search.
- Command palette with Ctrl/Cmd+K.
- Live backend connection indicator.
- Current session selector.

### GlobalSearch
Search across:
- frames
- targets
- sessions
- mesh artifacts
- logs
- API endpoints
- settings
- docs/prompts

### CommandPalette
Commands:
- Start camera
- Stop camera
- Run segmentation
- Confirm selected object
- Start reconstruction
- Stop reconstruction
- Export OBJ
- Open Blender
- Show pipeline debug
- Download logs

### OpsChatAssistant
A local UX helper panel. For now it can be rule-based/mock:
- “Why is reconstruction failing?”
- “Show blurry frames.”
- “Explain selected target quality.”
- “What should I fix before Blender export?”

## Pages

### 1. Overview
Cards:
- camera status
- frames accepted/rejected
- active target ID
- segmentation confidence
- pose confidence
- reconstruction status
- latest mesh score
- export status

### 2. Live Select
Main industrial console page:
- live camera stream
- segmentation overlay
- clickable/selectable masks
- face/object target chips
- mask confidence panel
- frame quality panel
- selected ROI preview
- confirm/cancel target buttons

### 3. Reconstruction Lab
- session control
- stage progress timeline
- logs panel
- fragment buffer view
- accepted/rejected view list
- pose graph mini visualization
- reconstruction parameter editor

### 4. Surface Atlas
- 2D stitched atlas preview
- selected ROI tiles
- overlap heatmap
- visibility score
- rejected overlap candidates

### 5. Mesh QA
- 3D mesh viewer using `@react-three/fiber` or `three.js`
- vertex/face count
- bounding box
- connected components
- outlier filter sliders
- before/after mesh tabs
- quality score

### 6. Blender Export
- export format selector: OBJ/PLY/STL/GLB
- texture export toggle
- open Blender button
- export history
- command output log

### 7. Pipeline Debug
Expose hidden parts:
- raw API endpoint map
- WebSocket events
- current in-memory registries
- queue state
- frame buffer state
- track registry
- mesh artifact index
- config viewer

### 8. Sessions
- table of reconstruction sessions
- status, created time, fragments processed, mesh path
- click to inspect logs and outputs

### 9. Artifacts
- frame images
- masks
- atlas images
- point clouds
- meshes
- downloadable links

### 10. Prompt Center
Give the user ready-to-copy prompts for Cursor/Claude when they want to continue implementation.

## Frontend module tree

```text
frontend/src/
├─ app/
│  ├─ App.tsx
│  ├─ routes.tsx
│  └─ providers.tsx
├─ components/
│  ├─ shell/AppShell.tsx
│  ├─ search/GlobalSearch.tsx
│  ├─ command/CommandPalette.tsx
│  ├─ chat/OpsChatAssistant.tsx
│  ├─ camera/LiveCameraPanel.tsx
│  ├─ segmentation/SegmentationOverlay.tsx
│  ├─ selection/TargetSelectionPanel.tsx
│  ├─ reconstruction/StageTimeline.tsx
│  ├─ mesh/MeshViewer.tsx
│  ├─ mesh/MeshQualityPanel.tsx
│  ├─ logs/LogViewer.tsx
│  └─ common/KpiCard.tsx
├─ pages/
│  ├─ Overview.tsx
│  ├─ LiveSelect.tsx
│  ├─ ReconstructionLab.tsx
│  ├─ SurfaceAtlas.tsx
│  ├─ MeshQA.tsx
│  ├─ BlenderExport.tsx
│  ├─ PipelineDebug.tsx
│  ├─ Sessions.tsx
│  ├─ Artifacts.tsx
│  └─ PromptCenter.tsx
├─ services/
│  ├─ apiClient.ts
│  ├─ websocketClient.ts
│  ├─ frameApi.ts
│  ├─ segmentationApi.ts
│  ├─ selectionApi.ts
│  ├─ reconstructionApi.ts
│  ├─ meshApi.ts
│  └─ blenderApi.ts
├─ types/
│  └─ domain.ts
└─ data/
   └─ mockData.ts
```

## Frontend Definition of Done

- User can see live camera or mock camera.
- User can click a mask to select object/face.
- Dashboard shows selected object through the pipeline.
- Reconstruction progress updates live.
- Mesh fixture can be loaded in Mesh QA page.
- Blender export page shows generated command and status.
- Hidden internal states are available in Pipeline Debug.
