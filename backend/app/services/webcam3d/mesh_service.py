import open3d as o3d

from app.services.webcam3d.config import MESH_DIR
from app.services.webcam3d.file_utils import ensure_dir


def create_mesh_from_pointcloud(video_id: str, pcd, mesh_depth: int):
    """
    Convert point cloud to triangle mesh using Poisson reconstruction.

    Point cloud: unordered 3D points.
    Mesh: vertices connected into triangular faces.
    Poisson reconstruction estimates a continuous surface from points + normals.
    """
    output_dir = MESH_DIR / video_id
    ensure_dir(output_dir)

    pointcloud_path = output_dir / "pointcloud.ply"
    mesh_obj_path = output_dir / "mesh.obj"
    mesh_ply_path = output_dir / "mesh.ply"
    mesh_stl_path = output_dir / "mesh.stl"

    o3d.io.write_point_cloud(str(pointcloud_path), pcd)

    mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pcd, depth=mesh_depth)
    mesh.compute_vertex_normals()

    o3d.io.write_triangle_mesh(str(mesh_obj_path), mesh)
    o3d.io.write_triangle_mesh(str(mesh_ply_path), mesh)
    o3d.io.write_triangle_mesh(str(mesh_stl_path), mesh)

    return {
        "pointcloud": str(pointcloud_path),
        "mesh_obj": str(mesh_obj_path),
        "mesh_ply": str(mesh_ply_path),
        "mesh_stl": str(mesh_stl_path),
        "vertex_count": len(mesh.vertices),
        "triangle_count": len(mesh.triangles),
    }

# TODO:
# - Remove low-density Poisson artifacts.
# - Add mesh smoothing and simplification.
# - Add ZIP export.
# - Add Blender cleanup script generation.
