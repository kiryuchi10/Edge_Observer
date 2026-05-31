# Slim architecture (canonical layout)

Per `docs/scan-system/` guides, Edge Reader uses **one backend** and **one primary frontend**.

## Directory map

```
edge_reader/
├── backend/                    # FastAPI unified server (:8000)
│   └── app/
│       ├── api/
│       │   ├── webcam3d/       # upload, process, mesh, face-mesh, WS
│       │   ├── edge_observer.py
│       │   └── v1/             # vision, mesh-stitch, video-stitch
│       ├── services/
│       │   ├── vision/         # mesh_stitch, panorama, vision_3d_pipeline (ex edge-agent)
│       │   ├── webcam3d/       # SfM, Poisson, Blender, face mesh
│       │   └── edge_observer/
│       └── integrations/
│           └── webcam3d_mount.py # direct router registration (no dynamic import)
├── frontend/                   # React/Vite scan dashboard (:5173)
│   ├── src/
│   └── kpi-dashboard/          # secondary KPI UI (:5180)
├── packages/
│   └── mesh_pipeline/          # atlas, stitch, blender helpers
├── fixtures/edge_observer/     # fixture-only demo data
├── data/webcam3d/              # uploads, frames, meshes (or legacy apps/webcam3d-backend)
└── docs/scan-system/           # files (21).zip production guides
```

## Pipelines (do not conflate)

| ID | Pipeline | Code |
|----|----------|------|
| A | Webcam SfM + Poisson | `backend/app/services/webcam3d/` |
| B | Face mesh extrusion | `backend/app/services/webcam3d/face_mesh_service.py` |
| C | Multi-view mesh ICP | `backend/app/services/vision/mesh_stitch.py` |
| D | Multi-camera 2D→3D | `packages/multi_camera_stitch/` |
| E | Edge Observer fixture | `backend/app/api/edge_observer.py` |

## Deprecated paths

| Old | New |
|-----|-----|
| `apps/webcam3d-backend/` | `backend/app/services/webcam3d/` + `backend/app/api/webcam3d/` |
| `apps/edge-agent/` | `backend/app/services/vision/` |
| `frontend/webcam3d-dashboard/` | `frontend/` |
| `apps.edge_agent.*` imports | `app.services.vision.*` (shims at `apps/edge_agent/` for scripts) |

## Run

```powershell
.\scripts\start_unified_demo.ps1
# Backend  http://127.0.0.1:8000/docs
# UI       http://127.0.0.1:5173/
# KPI      http://127.0.0.1:5180/
```

## Next (from scan-system guides)

- Smart Recording Guide UI + `/api/scan/analyze-recording-needs`
- NeuralRecon `mode=neuralrecon` production path
- Docker Compose 13-service stack (see `docs/scan-system/PRODUCTION_DEPLOYMENT_GUIDE.md`)
