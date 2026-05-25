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

See `docs/MCP_3D_MODELING_COMMANDS.md` for command syntax and MCP server instructions.


## Face Mesh Overlay Update

A new `Face Mesh Overlay` dashboard page was added. It draws polygon mesh faces over live webcam video and supports clicking/selecting individual polygon regions. See `docs/FACE_MESH_OVERLAY_SELECTION.md`.
