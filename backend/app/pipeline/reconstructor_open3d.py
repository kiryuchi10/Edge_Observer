"""Open3D ScalableTSDFVolume reconstruction — CPU fallback for edge devices."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Optional

import numpy as np


@dataclass
class RGBDFrame:
    color: np.ndarray
    depth: np.ndarray
    pose: np.ndarray
    mask: np.ndarray


@dataclass
class MeshResult:
    verts: np.ndarray
    faces: np.ndarray
    normals: np.ndarray
    voxel_count: int


class Open3DTSDFReconstructor:
    def __init__(
        self,
        voxel_length: float = 0.015,
        sdf_trunc: float = 0.06,
        depth_scale: float = 1000.0,
        depth_trunc: float = 3.0,
        width: int = 640,
        height: int = 480,
        fx: float = 525.0,
        fy: float = 525.0,
        cx: float = 319.5,
        cy: float = 239.5,
    ) -> None:
        import open3d as o3d

        self.voxel_length = voxel_length
        self.sdf_trunc = sdf_trunc
        self.depth_scale = depth_scale
        self.depth_trunc = depth_trunc
        self.volume = o3d.pipelines.integration.ScalableTSDFVolume(
            voxel_length=voxel_length,
            sdf_trunc=sdf_trunc,
            color_type=o3d.pipelines.integration.TSDFVolumeColorType.RGB8,
        )
        self.intrinsic = o3d.camera.PinholeCameraIntrinsic(width, height, fx, fy, cx, cy)

    def integrate_frame(self, frame: RGBDFrame) -> None:
        import open3d as o3d

        color_masked = frame.color.copy()
        color_masked[frame.mask == 0] = 0
        depth_masked = frame.depth.copy()
        depth_masked[frame.mask == 0] = 0.0
        depth_uint16 = (depth_masked * self.depth_scale).astype(np.uint16)
        rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
            o3d.geometry.Image(color_masked.astype(np.uint8)),
            o3d.geometry.Image(depth_uint16),
            depth_scale=self.depth_scale,
            depth_trunc=self.depth_trunc,
            convert_rgb_to_intensity=False,
        )
        self.volume.integrate(rgbd, self.intrinsic, np.linalg.inv(frame.pose))

    def extract_mesh(self) -> Optional[MeshResult]:
        import open3d as o3d

        mesh = self.volume.extract_triangle_mesh()
        mesh.compute_vertex_normals()
        verts = np.asarray(mesh.vertices, dtype=np.float32)
        faces = np.asarray(mesh.triangles, dtype=np.int32)
        normals = np.asarray(mesh.vertex_normals, dtype=np.float32)
        if len(verts) < 10:
            return None
        return MeshResult(verts=verts, faces=faces, normals=normals, voxel_count=len(verts))

    def reset(self) -> None:
        import open3d as o3d

        self.volume = o3d.pipelines.integration.ScalableTSDFVolume(
            voxel_length=self.voxel_length,
            sdf_trunc=self.sdf_trunc,
            color_type=o3d.pipelines.integration.TSDFVolumeColorType.RGB8,
        )

    async def integrate_async(self, frame: RGBDFrame) -> None:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self.integrate_frame, frame)

    async def extract_mesh_async(self) -> Optional[MeshResult]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self.extract_mesh)


class MonocularDepthEstimator:
    """MiDaS monocular depth for RGB-only edge input."""

    def __init__(self, model_type: str = "MiDaS_small") -> None:
        import torch

        self.device = "cpu"
        self.model = torch.hub.load("intel-isl/MiDaS", model_type, trust_repo=True)
        self.model.eval()
        transforms = torch.hub.load("intel-isl/MiDaS", "transforms", trust_repo=True)
        self.transform = transforms.small_transform if model_type == "MiDaS_small" else transforms.default_transform

    def estimate(self, frame: np.ndarray) -> np.ndarray:
        import torch

        rgb = frame if frame.shape[2] == 3 else frame
        inp = self.transform(rgb).to(self.device)
        with torch.no_grad():
            prediction = self.model(inp)
            prediction = torch.nn.functional.interpolate(
                prediction.unsqueeze(1),
                size=frame.shape[:2],
                mode="bicubic",
                align_corners=False,
            ).squeeze()
        depth = prediction.cpu().numpy()
        d_min, d_max = depth.min(), depth.max()
        if d_max > d_min:
            depth = 0.5 + 2.5 * (depth - d_min) / (d_max - d_min)
        return depth.astype(np.float32)
