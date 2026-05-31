# Edge Observer + Webcam Object 3D Reconstruction Spec Pack

This pack converts the uploaded NeuralRecon webcam demo, Edge Reader fixes, mesh outputs, and the current Edge_Observer repo direction into implementation-ready documentation and prompts for Cursor and Claude.

## Goal
Build an edge-first webcam system where a user selects an object/face/person part from live frames, tracks the selected segmentation across multiple viewpoints, stitches usable 2D surface views, reconstructs a 3D point cloud/mesh, filters statistically inconsistent geometry, and exports OBJ/PLY/STL to Blender.

## Recommended first branch
```bash
git checkout -b feature/webcam-object-3d-reconstruction-spec develop
```

## Execution order
1. Read `docs/00_CURRENT_STATE_ASSESSMENT.md`.
2. Use Cursor prompt `prompts/cursor/01_backend_pipeline_prompt.md`.
3. Use Claude prompt `prompts/claude/01_dashboard_ui_prompt.md`.
4. Implement API contracts in `api_contracts/openapi_reconstruction_contract.yaml`.
5. Add dashboard pages from `docs/03_FRONTEND_DASHBOARD_SPEC.md`.
6. Run branch script in `scripts/create_reconstruction_branches.sh` or `.ps1`.

## Included outputs
- Current-state assessment
- Backend detailed module specification
- Frontend/dashboard detailed module specification
- API contracts
- Algorithm design
- Data model design
- Cursor prompts
- Claude prompts
- Branch creation scripts
- Kiro-style requirements/design/tasks
- Demo frame and mesh inventory
