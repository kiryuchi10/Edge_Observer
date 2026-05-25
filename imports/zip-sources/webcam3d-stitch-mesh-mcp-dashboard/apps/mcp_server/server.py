"""
MCP-style 3D modeling tool server.
Run:
  cd apps/mcp_server
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements.txt
  python server.py

Tools expose command-like modeling actions to Claude Desktop/Cursor MCP clients.
"""
from pathlib import Path
from uuid import uuid4
import math
import numpy as np
import open3d as o3d

try:
    from mcp.server.fastmcp import FastMCP
except Exception as exc:
    raise RuntimeError("Install MCP package first: pip install mcp") from exc

mcp = FastMCP("webcam3d-modeling-mcp")
OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(exist_ok=True)

def save(mesh, name):
    mesh.compute_vertex_normals()
    obj = OUT / f"{name}.obj"
    stl = OUT / f"{name}.stl"
    ply = OUT / f"{name}.ply"
    o3d.io.write_triangle_mesh(str(obj), mesh)
    o3d.io.write_triangle_mesh(str(stl), mesh)
    o3d.io.write_triangle_mesh(str(ply), mesh)
    return {"obj": str(obj), "stl": str(stl), "ply": str(ply), "vertices": len(mesh.vertices), "triangles": len(mesh.triangles)}

@mcp.tool()
def make_circle(radius: float = 1.0, thickness: float = 0.05, segments: int = 96) -> dict:
    """Create a mesh disk from a CAD-like circle command."""
    mesh = o3d.geometry.TriangleMesh.create_cylinder(radius=radius, depth=thickness, resolution=segments)
    return save(mesh, f"circle_{uuid4().hex[:8]}")

@mcp.tool()
def make_cube(size: float = 1.0) -> dict:
    """Create a cube mesh."""
    mesh = o3d.geometry.TriangleMesh.create_box(width=size, height=size, depth=size)
    mesh.translate((-size/2, -size/2, -size/2))
    return save(mesh, f"cube_{uuid4().hex[:8]}")

@mcp.tool()
def make_cylinder(radius: float = 1.0, height: float = 1.0, segments: int = 96) -> dict:
    """Create a cylinder mesh."""
    mesh = o3d.geometry.TriangleMesh.create_cylinder(radius=radius, depth=height, resolution=segments)
    return save(mesh, f"cylinder_{uuid4().hex[:8]}")

@mcp.tool()
def make_sphere(radius: float = 1.0, resolution: int = 48) -> dict:
    """Create a sphere mesh."""
    mesh = o3d.geometry.TriangleMesh.create_sphere(radius=radius, resolution=resolution)
    return save(mesh, f"sphere_{uuid4().hex[:8]}")

if __name__ == "__main__":
    mcp.run()
