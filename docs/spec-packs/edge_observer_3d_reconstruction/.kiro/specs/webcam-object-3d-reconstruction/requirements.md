# Requirements — Webcam Selected Object 3D Reconstruction

## User story
As an operator, I want to select a visible object or face from webcam frames, collect multiple views of only that target, reconstruct a clean 3D mesh, and send it to Blender.

## Functional requirements

1. The system shall ingest webcam frames or uploaded frames.
2. The system shall compute frame quality metrics.
3. The system shall run segmentation and expose selectable masks.
4. The user shall select and confirm one target mask.
5. The system shall track the selected target across frames.
6. The system shall buffer accepted multi-view observations.
7. The system shall reconstruct a point cloud/mesh from selected target views.
8. The system shall filter non-overlapping or statistically inconsistent geometry.
9. The system shall calculate mesh QA metrics.
10. The system shall export OBJ/PLY/STL/GLB and support Blender handoff.
11. The dashboard shall expose hidden states: frame buffer, masks, tracks, pose graph, overlap graph, mesh filters, logs.

## Non-functional requirements

- Demo mode must work without GPU and without NeuralRecon installed.
- API contracts must be explicit.
- WebSocket progress must be available.
- All artifacts must be reproducible from stored events.
- Raspberry Pi edge mode must tolerate unstable networks.
