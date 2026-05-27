# Webcam3D Stitch Mesh + MCP Modeling Dashboard

Improved full-stack dashboard for:

- webcam/video upload
- frame extraction
- sparse SfM-style meshing
- OBJ/PLY/STL export
- Three.js mesh preview
- command-based 3D modeling
- MCP server skeleton for commands like `make circle`

## Run backend

```bat
cd apps/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run frontend

```bat
cd apps/frontend
npm install
npm run dev
```

Open:

```txt
http://localhost:5173
```

## Modeling commands

```txt
make circle radius 2 height 0.05
make cube size 1.5
make cylinder radius 1 height 3
make sphere radius 1
make ring radius 2 tube 0.1
```

The backend command endpoint is:

```txt
POST /api/modeling/command
```

The dashboard also supports mesh upload:

```txt
POST /api/modeling/upload-mesh
```

## Video meshing pipeline

```txt
upload/record video → extract frames → SIFT/ORB matching → Essential Matrix + RANSAC → recoverPose → triangulate points → Open3D point cloud → Poisson mesh → OBJ/PLY/STL
```

## Included docs

- [MCP commands](./MCP_3D_MODELING_COMMANDS.md)
- [Face mesh overlay](./FACE_MESH_OVERLAY_SELECTION.md)
- [Blender + Figma MCP integration](./INTEGRATION_BLENDER_FIGMA_MCP.md)
- Quality / SOP / TDS: `docs/Quality_Manual_Webcam3D_MCP.md` 등 (repo `docs/`)

## Current paths (this branch)

| Service | Port | Path |
|---------|------|------|
| Webcam3D backend | 8010 | `apps/webcam3d-backend` |
| Dashboard | 5173 | `frontend/webcam3d-dashboard` |
| Unified MCP + mesh-stitch | 8000 | `backend/app` |
| Blender | — | `C:\Program Files\Blender Foundation\Blender 4.5\blender-launcher.exe` |
