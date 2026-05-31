# Legacy apps/ folder

**Canonical code now lives under `backend/` and `frontend/`.**

| Legacy app | Status | Canonical location |
|------------|--------|-------------------|
| `apps/webcam3d-backend/` | Deprecated (reference only) | `backend/app/services/webcam3d/`, `backend/app/api/webcam3d/` |
| `apps/edge-agent/` | Deprecated (reference only) | `backend/app/services/vision/` |
| `apps/edge_agent/` | Compatibility shims | Re-exports `app.services.vision.*` |

Unified backend mounts all routes via `backend/app/main.py` on port **8000**.

See `docs/ARCHITECTURE_SLIM.md` and `docs/scan-system/` for the full scan-system spec.
