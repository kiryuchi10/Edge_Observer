# Dashboard + AIML integration (reference HTML + unified backend)

## Branch

`feature/dashboard-neuralrecon-aiml-integration` (from `feature/webcam3d-demo-walkthrough`)

## Reference dashboards (from Downloads)

| File | Served at |
|------|-----------|
| `frontend/reference-dashboards/neuralrecon_dashboard.html` | http://127.0.0.1:8000/dashboards/neuralrecon_dashboard.html |
| `frontend/reference-dashboards/vision3d_mcp_platform_dashboard.html` | http://127.0.0.1:8000/dashboards/vision3d_mcp_platform_dashboard.html |

## AIML code (`packages/neuralrecon_aiml/`)

From `neuralrecon_aiml_suite.zip`:

| Module | Path |
|--------|------|
| Enhanced NeuCon | `models/enhanced_neucon_network.py` |
| Training | `training/train_enhanced.py` |
| Super-resolution | `superres/superres_pipeline.py` |
| Gen3D | `gen3d/gen3d_pipeline.py` |
| Augmentation | `augmentation/augmentation_extended.py` |
| Evaluation | `evaluation/evaluation_enhanced.py` |

## Unified API (port 8000)

| API | Purpose |
|-----|---------|
| `GET /api/aiml/info` | List AIML module files |
| `POST /api/superres/upscale` | CPU super-res stub |
| `POST /api/gen3d/image-to-3d` | Placeholder mesh |
| `GET/POST /api/jobs*` | NeuralRecon dashboard jobs |
| `POST /api/jobs/upload` | Video → Vision3D pipeline |

## Run

```powershell
.\scripts\start_unified_demo.ps1 -OpenBrowser
```

Single backend entry: `backend/app/` — no separate `:8010` / `:8020` processes.
