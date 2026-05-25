# MCP 3D Modeling Commands

This project supports two command paths:

1. REST endpoint used by the dashboard:

```bash
curl -X POST http://localhost:8000/api/modeling/command   -H "Content-Type: application/json"   -d "{"command":"make circle radius 2 height 0.05"}"
```

2. MCP server skeleton for Claude/Cursor MCP clients:

```bash
cd apps/mcp_server
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python server.py
```

## Supported natural commands

```txt
make circle radius 2 height 0.05
make cube size 1.5
make cylinder radius 1 height 3
make sphere radius 1
make ring radius 2 tube 0.1
```

## Why circle becomes a disk

OBJ/STL/PLY store mesh surfaces. A pure CAD circle is a curve, not a mesh body. Therefore `make circle` creates a thin cylinder/disk so it can be previewed in Three.js and exported to Blender/SolidWorks workflows.

## Dashboard workflow

1. Use **MCP Commands** panel to create primitive meshes.
2. Preview the created OBJ in the center Three.js viewer.
3. Download OBJ/PLY/STL from the control panel.
4. Upload external OBJ/PLY/STL files through the same command panel.
5. Use video upload/webcam recording for reconstruction mode.

## Future CAD/NURBS upgrade

- Add Blender Python backend for true curves and bevel/extrude operations.
- Add FreeCAD Python exporter for STEP/IGES.
- Add command parser for boolean operations: union, subtract, intersect.
- Add sketch plane commands: create circle on XY, extrude 5mm, fillet edge 2mm.
