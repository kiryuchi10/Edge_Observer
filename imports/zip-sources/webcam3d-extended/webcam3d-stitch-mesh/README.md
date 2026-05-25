# Webcam3D Stitch Mesh

A boilerplate full-stack project for converting multi-angle webcam/video input into frames, sparse point cloud, and mesh files.

## Pipeline

```txt
Webcam/Video
  -> frame extraction
  -> feature detection and matching
  -> RANSAC + Essential Matrix
  -> camera pose recovery
  -> triangulation
  -> point cloud
  -> Poisson mesh reconstruction
  -> OBJ / PLY / STL export
```

## Stack

- Backend: FastAPI, OpenCV, NumPy, Open3D
- Frontend: React, Vite, TypeScript, TailwindCSS, Axios
- Output: pointcloud.ply, mesh.obj, mesh.ply, mesh.stl

## Backend Setup

```bash
cd apps/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health check:

```txt
http://localhost:8000/api/health
```

## Frontend Setup

```bash
cd apps/frontend
npm install
npm run dev
```

Open:

```txt
http://localhost:5173
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Backend status |
| POST | /api/upload/video | Upload video |
| POST | /api/process/extract-frames | Extract frames |
| POST | /api/process/reconstruct | Build point cloud and mesh |
| GET | /api/mesh/{video_id}/{filename} | Download mesh/pointcloud files |

## Math Notes

### Camera intrinsic matrix

```txt
K = [ fx  0  cx ]
    [  0 fy  cy ]
    [  0  0   1 ]
```

`fx/fy` represent focal length in pixels. `cx/cy` are the optical center.

### Essential Matrix

The Essential Matrix encodes relative rotation and translation between two calibrated camera views.

```txt
x2^T E x1 = 0
```

### Triangulation

Triangulation recovers 3D points by intersecting two camera rays from matched 2D points.

### Poisson reconstruction

Poisson reconstruction estimates a continuous surface from oriented points and normals.

## Current MVP Limitations

- Approximate camera calibration only.
- No global bundle adjustment.
- Scale is arbitrary.
- Textureless, reflective, transparent, or black objects may fail.
- Generated STL/OBJ is mesh, not true CAD NURBS.

## Recommended Next Steps

1. Add webcam recording component.
2. Add blur/duplicate frame filtering.
3. Add COLMAP mode for robust SfM.
4. Add MiDaS/ZoeDepth depth estimation mode.
5. Add ArUco marker calibration.
6. Add Three.js mesh preview.
7. Add Blender cleanup script.
8. Add FreeCAD/Rhino STEP export workflow for SolidWorks.


## Extended MVP Additions

This version also includes:

- `WebcamRecorder.tsx`: browser webcam recording using `MediaRecorder`
- `MeshViewer.tsx`: placeholder panel for future three.js OBJ/PLY preview
- `LogPanel.tsx`: frontend pipeline logs
- `GET /api/mesh/{video_id}/download/all.zip`: downloads all generated outputs as ZIP
- `scripts/blender_cleanup.py`: Blender-side mesh cleanup helper

### Blender cleanup workflow

1. Generate `mesh.obj` from the frontend pipeline.
2. Open `scripts/blender_cleanup.py`.
3. Replace `YOUR_VIDEO_ID` with the generated `video_id`.
4. Run the script inside Blender.
5. Export cleaned OBJ, then optionally convert to STL/STEP through Blender, FreeCAD, or Rhino.

### Next engineering tasks

1. Replace placeholder MeshViewer with `three.js` OBJLoader/PLYLoader.
2. Add ArUco marker calibration.
3. Add COLMAP reconstruction mode.
4. Add MiDaS/ZoeDepth monocular depth mode.
5. Add background job queue for long reconstructions.
