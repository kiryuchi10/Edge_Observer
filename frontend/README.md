# Edge Reader frontend

Primary React/Vite dashboard for 3D scan, Webcam3D, Face Mesh, and Edge Observer.

```powershell
cd frontend
npm install
npm run dev   # http://127.0.0.1:5173
```

API proxy targets unified backend at `:8000` (see `vite.config.ts`).

Secondary KPI dashboard: `frontend/kpi-dashboard/` on `:5180`.

**Note:** `frontend/webcam3d-dashboard/` was merged into this folder. Remove any leftover empty subdirectory locally if present.
