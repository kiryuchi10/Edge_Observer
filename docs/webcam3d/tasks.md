# Development Tasks

## Phase 1: MVP

- [x] FastAPI app skeleton
- [x] Video upload endpoint
- [x] Frame extraction endpoint
- [x] Sparse reconstruction endpoint
- [x] Open3D mesh export
- [x] React upload UI
- [x] Parameter panel
- [x] Download panel

## Phase 2: Usability

- [ ] WebcamRecorder.tsx
- [ ] Drag/drop upload
- [ ] Upload progress bar
- [ ] Processing logs
- [ ] ZIP download endpoint
- [ ] MeshViewer.tsx with Three.js

## Phase 3: CV Accuracy

- [ ] Blur frame removal
- [ ] Duplicate frame removal
- [ ] Better frame selection by optical flow
- [ ] Camera calibration with checkerboard
- [ ] ArUco marker pose estimation

## Phase 4: Advanced Reconstruction

- [ ] COLMAP integration
- [ ] MiDaS/ZoeDepth integration
- [ ] Multi-camera synchronization
- [ ] Global bundle adjustment
- [ ] Texture mapping

## Phase 5: CAD Workflow

- [ ] Blender cleanup script
- [ ] Mesh smoothing/decimation
- [ ] Quad remesh guide
- [ ] FreeCAD STEP conversion script
- [ ] SolidWorks import guide


## Added in extended boilerplate

- [x] Browser webcam recording component
- [x] Pipeline log panel
- [x] Mesh viewer placeholder
- [x] ZIP download endpoint
- [x] Blender cleanup starter script

## Next implementation prompts for Cursor

1. Implement real `MeshViewer.tsx` using three.js OBJLoader.
2. Add backend WebSocket progress events.
3. Add `routes_zip.py` if ZIP logic grows.
4. Add `aruco_service.py` for marker-based camera pose.
5. Add `colmap_service.py` wrapper.
