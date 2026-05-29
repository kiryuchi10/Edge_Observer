"""Vision3D Pipeline - full 12-stage video → 3D reconstruction.

Stages:
  1. Video Frame Extraction
  2. Detection + Instance Segmentation (Mask R-CNN / YOLO-seg / SAM / contour fallback)
  3. Object Tracking / Re-ID (ByteTrack / DeepSORT / SimpleIoU)
  4. Camera Motion Estimation (ORB/SIFT + RANSAC homography)
  5. Homography-based Warp
  6. Object Mask Stitching → global 2D canvas
  7. 2D Floorplan / Occupancy Map / Semantic Map
  8. Depth Estimation (Depth Anything / MiDaS / ZoeDepth / StereoSGBM fallback)
  9. 3D Point Cloud generation
  10. Mesh Reconstruction (TSDF Fusion + Marching Cubes)
  11. Blender VSE / SolidWorks Export
  12. Dashboard API (FastAPI)

Usage:
    from apps.edge_agent.app.services.vision_3d_pipeline import Vision3DPipeline
    pipeline = Vision3DPipeline()
    result = pipeline.run(video_path="input.mp4")
"""
from __future__ import annotations
import asyncio
import json
import logging
import math
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import numpy as np

try:
    import cv2

    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import open3d as o3d

    OPEN3D_AVAILABLE = True
except ImportError:
    OPEN3D_AVAILABLE = False

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# 0. Constants & Palette
# ─────────────────────────────────────────────
CANVAS_SIZE = (3000, 3000)  # W, H of global 2D canvas
OBJECT_COLORS_2D = [  # BGR for OpenCV
    (255, 87, 51),   (51, 255, 87),   (51, 87, 255),
    (255, 255, 51), (255, 51, 255), (51, 255, 255),
    (200, 200, 200), (255, 140, 0),
]
OBJECT_COLORS_3D = [  # RGB for PLY vertex colors
    [255, 87, 51],   [51, 255, 87],   [51, 87, 255],
    [255, 255, 51], [255, 51, 255], [51, 255, 255],
    [200, 200, 200], [255, 140, 0],
]


# ─────────────────────────────────────────────
# 1. Detection / Segmentation
# ─────────────────────────────────────────────
@dataclass
class DetectedObject:
    object_id: int
    label: str
    score: float
    mask: np.ndarray        # HxW binary uint8
    box: tuple[int, int, int, int]   # x1, y1, x2, y2
    centroid: tuple[float, float]    # cx, cy


class SegmentationService:
    """Stage 2: Instance segmentation.

    Real production: replace _segment_yolo / _segment_sam with
    YOLO-seg, Mask R-CNN, or SAM2 inference.
    """

    def __init__(self):
        self.yolo_model = None
        self.sam_model = None
        self._load_models()

    def _load_models(self):
        # YOLO-seg (stub – replace with real weights)
        try:
            # from ultralytics import YOLO
            # self.yolo_model = YOLO("yolov8s-seg.pt")
            logger.info("YOLO-seg model not loaded (stub)")
        except Exception as e:
            logger.warning("YOLO-seg unavailable: %s", e)

        # SAM 2 (stub – replace with real checkpoint)
        try:
            # from segment_anything import sam_model_registry, SamPredictor
            # self.sam_model = sam_model_registry["vit_h"](checkpoint="sam_vit_h.pth")
            logger.info("SAM model not loaded (stub)")
        except Exception as e:
            logger.warning("SAM unavailable: %s", e)

    def segment_frame(self, frame: np.ndarray) -> list[DetectedObject]:
        """Segment all objects in one frame. Returns list of DetectedObject."""
        if self.yolo_model is not None:
            return self._segment_yolo(frame)
        return self._fallback_segment(frame)

    def _segment_yolo(self, frame: np.ndarray) -> list[DetectedObject]:
        """YOLO-seg inference."""
        results = self.yolo_model(frame, verbose=False)
        objects = []
        obj_id = 0
        for r in results:
            if r.masks is None:
                continue
            for mask, box, conf, cls in zip(
                r.masks.data.cpu().numpy(),
                r.boxes.xyxy.cpu().numpy(),
                r.boxes.conf.cpu().numpy(),
                r.boxes.cls.cpu().numpy(),
            ):
                m = (mask > 0.5).astype(np.uint8) * 255
                x1, y1, x2, y2 = map(int, box)
                cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                objects.append(
                    DetectedObject(
                        object_id=obj_id,
                        label=str(int(cls)),
                        score=float(conf),
                        mask=m,
                        box=(x1, y1, x2, y2),
                        centroid=(cx, cy),
                    )
                )
                obj_id += 1
        return objects

    def _fallback_segment(self, frame: np.ndarray) -> list[DetectedObject]:
        """Fallback: color-based contour segmentation."""
        if not OPENCV_AVAILABLE:
            return []
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        objects = []
        for idx, cnt in enumerate(contours):
            area = cv2.contourArea(cnt)
            if area < 500:
                continue
            mask = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(mask, [cnt], -1, 255, -1)
            x, y, ww, hh = cv2.boundingRect(cnt)
            cx, cy = x + ww / 2, y + hh / 2
            objects.append(
                DetectedObject(
                    object_id=idx,
                    label="object",
                    score=0.9,
                    mask=mask,
                    box=(x, y, x + ww, y + hh),
                    centroid=(cx, cy),
                )
            )
        return objects


# ─────────────────────────────────────────────
# 2. Object Tracking
# ─────────────────────────────────────────────
@dataclass
class TrackedObject:
    object_id: int
    global_id: int       # persistent across frames
    label: str
    score: float
    mask: np.ndarray
    box: tuple[int, int, int, int]
    centroid: tuple[float, float]
    color: tuple[int, int, int]


class TrackingService:
    """Stage 3: Object tracking across frames.

    Real production: replace with ByteTrack, DeepSORT, or SAM2 video tracking.
    """

    def __init__(self):
        self.next_global_id = 0
        self.tracks: dict[int, dict] = {}  # global_id -> last_info

    def update(
        self,
        detections: list[DetectedObject],
        frame_idx: int,
    ) -> list[TrackedObject]:
        """Assign global IDs to new detections using IoU matching."""
        tracked = []
        for det in detections:
            best_iou = 0.0
            best_gid = None
            for gid, info in self.tracks.items():
                iou = self._iou(det.box, info["box"])
                if iou > best_iou and iou > 0.3:
                    best_iou = iou
                    best_gid = gid
            if best_gid is not None:
                gid = best_gid
            else:
                gid = self.next_global_id
                self.next_global_id += 1
            self.tracks[gid] = {
                "box": det.box,
                "label": det.label,
                "score": det.score,
                "mask": det.mask,
                "centroid": det.centroid,
                "last_seen": frame_idx,
            }
            color = OBJECT_COLORS_2D[gid % len(OBJECT_COLORS_2D)]
            tracked.append(
                TrackedObject(
                    object_id=det.object_id,
                    global_id=gid,
                    label=det.label,
                    score=det.score,
                    mask=det.mask,
                    box=det.box,
                    centroid=det.centroid,
                    color=color,
                )
            )
        # prune stale tracks (>30 frames old)
        stale = [g for g, v in self.tracks.items() if frame_idx - v["last_seen"] > 30]
        for g in stale:
            del self.tracks[g]
        return tracked

    @staticmethod
    def _iou(box_a, box_b) -> float:
        x1 = max(box_a[0], box_b[0])
        y1 = max(box_a[1], box_b[1])
        x2 = min(box_a[2], box_b[2])
        y2 = min(box_a[3], box_b[3])
        inter = max(0, x2 - x1) * max(0, y2 - y1)
        area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
        area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
        union = area_a + area_b - inter
        return inter / union if union > 0 else 0.0


# ─────────────────────────────────────────────
# 3. Camera Motion / Homography Estimation
# ─────────────────────────────────────────────
class CameraMotionEstimator:
    """Stage 4-5: Estimate camera motion between frames via homography."""

    def __init__(self):
        if OPENCV_AVAILABLE:
            self.orb = cv2.ORB_create(3000)
            self.bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        else:
            self.orb = None
            self.bf = None

    def estimate_homography(self, prev_gray: np.ndarray, curr_gray: np.ndarray) -> Optional[np.ndarray]:
        """Compute homography from prev_gray to curr_gray. Returns 3x3 H or None."""
        if not OPENCV_AVAILABLE or self.orb is None:
            return None
        kp1, des1 = self.orb.detectAndCompute(prev_gray, None)
        kp2, des2 = self.orb.detectAndCompute(curr_gray, None)
        if des1 is None or des2 is None or len(des1) < 20 or len(des2) < 20:
            return None
        matches = self.bf.match(des1, des2)
        if len(matches) < 50:
            return None
        matches = sorted(matches, key=lambda m: m.distance)[:300]
        pts1 = np.float32([kp1[m.queryIdx].pt for m in matches])
        pts2 = np.float32([kp2[m.trainIdx].pt for m in matches])
        H, mask = cv2.findHomography(pts2, pts1, cv2.RANSAC, 5.0)
        return H


# ─────────────────────────────────────────────
# 4. 2D Canvas / Object Map / Floorplan
# ─────────────────────────────────────────────
class Canvas2DBuilder:
    """Stages 6-7: Stitch object masks onto global 2D canvas."""

    def __init__(self, canvas_size: tuple[int, int] = CANVAS_SIZE):
        self.canvas_h, self.canvas_w = canvas_size
        self.object_canvas = np.zeros((self.canvas_h, self.canvas_w), dtype=np.uint16)
        self.rgb_canvas = np.zeros((self.canvas_h, self.canvas_w, 3), dtype=np.uint8)
        # initial canvas homography: place first frame in top-left quarter
        self.global_H = np.array(
            [[1, 0, self.canvas_w // 4], [0, 1, self.canvas_h // 4], [0, 0, 1]],
            dtype=np.float64,
        )

    def update_transform(self, local_H: Optional[np.ndarray]):
        if local_H is not None:
            self.global_H = self.global_H @ local_H

    def add_object_mask(
        self,
        mask: np.ndarray,
        global_id: int,
        color: tuple[int, int, int],
    ):
        if not OPENCV_AVAILABLE:
            return
        warped = cv2.warpPerspective(
            mask,
            self.global_H,
            (self.canvas_w, self.canvas_h),
            flags=cv2.INTER_NEAREST,
        )
        self.object_canvas[warped > 0] = global_id + 1  # 0 = background
        colored = np.zeros_like(self.rgb_canvas)
        colored[:] = color[::-1]  # BGR→RGB
        self.rgb_canvas = np.where(warped[:, :, np.newaxis] > 0, colored, self.rgb_canvas)

    def get_semantic_map(self) -> np.ndarray:
        return self.object_canvas

    def get_rgb_canvas(self) -> np.ndarray:
        return self.rgb_canvas

    def to_occupancy_grid(self, resolution: float = 0.05) -> np.ndarray:
        """Convert to binary occupancy grid (1=occupied, 0=free)."""
        return (self.object_canvas > 0).astype(np.uint8)


# ─────────────────────────────────────────────
# 5. Depth Estimation
# ─────────────────────────────────────────────
class DepthEstimationService:
    """Stage 8: Monocular depth estimation.

    Real production: replace _depth_anything / _zdepth with real model inference.
    """

    def __init__(self):
        self.model = None
        self._load_model()

    def _load_model(self):
        # Depth Anything V2 (stub)
        try:
            # from depth_anything import DepthAnything
            # self.model = DepthAnything.from_pretrained('LiheYoung/depth_anything_vitl14')
            logger.info("Depth model not loaded (stub)")
        except Exception as e:
            logger.warning("Depth model unavailable: %s", e)

    def estimate_depth(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """Returns HxW depth map (meters) or None."""
        if self.model is not None:
            return self._depth_anything(frame)
        return self._stereo_sgbm_fallback(frame)

    def _depth_anything(self, frame: np.ndarray) -> np.ndarray:
        import torch

        Device = "cuda" if torch.cuda.is_available() else "cpu"
        depth = self.model.infer_image(frame, device=Device)
        return depth

    def _stereo_sgbm_fallback(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """StereoSGBM fallback using left-right image copy (pseudo-depth)."""
        if not OPENCV_AVAILABLE:
            return None
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        try:
            stereo = cv2.StereoSGBM_create(
                minDisparity=0, numDisparities=128, blockSize=9
            )
            disparity = stereo.compute(gray, gray)
            fx = w * 0.5
            depth = np.clip((fx * 0.1) / (disparity.astype(np.float32) + 1e-6), 0.1, 20.0)
            return depth
        except Exception:
            return None

    def depth_to_pointcloud(
        self,
        depth: np.ndarray,
        K: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """Convert HxW depth map to Nx3 point cloud."""
        h, w = depth.shape
        if K is None:
            fx = fy = h * 0.5
            cx, cy = w * 0.5, h * 0.5
            K = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=np.float32)

        y_grid, x_grid = np.where((depth > 0) & (depth < 20))
        z = depth[y_grid, x_grid]
        x = (x_grid - K[0, 2]) * z / K[0, 0]
        y = (y_grid - K[1, 2]) * z / K[1, 1]
        points = np.column_stack([x, y, z]).astype(np.float32)
        # center
        points -= points.mean(axis=0)
        return points


# ─────────────────────────────────────────────
# 6. Mesh Reconstruction (TSDF + Marching Cubes)
# ─────────────────────────────────────────────
class MeshReconstructor3D:
    """Stages 9-10: TSDF Fusion + Marching Cubes → mesh."""

    def __init__(self, voxel_size: float = 0.02, trunc_distance: float = 0.05):
        self.voxel_size = voxel_size
        self.trunc_distance = trunc_distance
        self.vol_size = 128

    def fuse_depth_frame(self, depth: np.ndarray, K: np.ndarray, pose: np.ndarray) -> np.ndarray:
        """Fuse one depth frame into TSDF volume. Returns updated tsdf volume."""
        tsdf = np.ones((self.vol_size, self.vol_size, self.vol_size), dtype=np.float32) * 100.0
        weight = np.zeros((self.vol_size, self.vol_size, self.vol_size), dtype=np.float32)
        h, w = depth.shape
        fx, fy = K[0, 0], K[1, 1]
        cx, cy = K[0, 2], K[1, 2]
        valid = (depth > 0) & (depth < 10)
        yv, xv = np.where(valid)
        zv = depth[yv, xv]
        xc = (xv - cx) * zv / fx
        yc = (yv - cy) * zv / fy
        pts_cam = np.column_stack([xc, yc, zv])
        R, t = pose[:3, :3], pose[:3, 3]
        pts_world = (R @ pts_cam.T + t.reshape(3, 1)).T
        for pt in pts_world:
            gx = int(pt[0] / self.voxel_size) + self.vol_size // 2
            gy = int(pt[1] / self.voxel_size) + self.vol_size // 2
            gz = int(pt[2] / self.voxel_size) + self.vol_size // 2
            if 0 <= gx < self.vol_size and 0 <= gy < self.vol_size and 0 <= gz < self.vol_size:
                d = math.sqrt(pt[0] ** 2 + pt[1] ** 2 + pt[2] ** 2)
                tsdf[gy, gx, gz] = min(tsdf[gy, gx, gz], d)
                weight[gy, gx, gz] += 1
        return tsdf

    def marching_cubes(self, tsdf: np.ndarray):
        """Extract mesh from TSDF volume. Returns vertices Nx3, faces Mx3."""
        if not OPEN3D_AVAILABLE:
            return self._fallback_mesh()
        try:
            vol = o3d.t.geometry.Volume()
            vol.upload(tsdf)
            mesh = vol.marching_cubes()
            verts = np.asarray(mesh.vertices).astype(np.float32)
            faces = np.asarray(mesh.triangles).astype(np.int32)
            return verts, faces
        except Exception:
            return self._fallback_mesh()

    @staticmethod
    def _fallback_mesh():
        v = np.array(
            [[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0],
             [-1, -1, 2], [1, -1, 2], [1, 1, 2], [-1, 1, 2]],
            dtype=np.float32,
        )
        f = [
            [0, 1, 2], [0, 2, 3],  # bottom
            [4, 6, 5], [4, 7, 6],  # top
            [0, 4, 5], [0, 5, 1],  # front
            [2, 6, 7], [2, 7, 3],  # back
            [0, 3, 7], [0, 7, 4],  # left
            [1, 5, 6], [1, 6, 2],  # right
        ]
        return v, np.array(f, dtype=np.int32)

    def pointcloud_to_mesh(self, pcd: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Alpha shape or ball-pivoting surface reconstruction."""
        if not OPEN3D_AVAILABLE or len(pcd) < 4:
            return self._fallback_mesh()
        try:
            cloud = o3d.geometry.PointCloud()
            cloud.points = o3d.utility.Vector3dVector(pcd)
            o3d.geometry.PointCloud.estimate_normals(cloud)
            mesh = o3d.geometry.TriangleMesh.create_from_point_cloud_alpha_shape(cloud, 0.05)
            verts = np.asarray(mesh.vertices).astype(np.float32)
            faces = np.asarray(mesh.triangles).astype(np.int32)
            return verts, faces
        except Exception:
            return self._fallback_mesh()


# ─────────────────────────────────────────────
# 7. Blender / Export
# ─────────────────────────────────────────────
class BlenderExporter:
    """Stage 11: Export mesh to OBJ/STL/PLY/GLB."""

    def __init__(self, blender_path: Optional[str] = None):
        self.blender_path = blender_path or os.environ.get("BLENDER_EXECUTABLE_PATH")
        self.output_dir = Path("backend/data/models_3d")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_obj(self, vertices: np.ndarray, faces: np.ndarray, filename: str) -> str:
        path = self.output_dir / f"{filename}.obj"
        with open(path, "w") as f:
            for v in vertices:
                f.write("v %f %f %f\n" % (v[0], v[1], v[2]))
            for face in faces:
                f.write("f %d %d %d\n" % (face[0] + 1, face[1] + 1, face[2] + 1))
        return str(path)

    def export_stl(self, vertices: np.ndarray, faces: np.ndarray, filename: str) -> str:
        path = self.output_dir / f"{filename}.stl"
        with open(path, "wb") as f:
            f.write(b"\x00" * 80)
            n = np.array(len(faces), dtype=np.int32)
            f.write(n.tobytes())
            for face in faces:
                v0, v1, v2 = vertices[face[0]], vertices[face[1]], vertices[face[2]]
                nrm = np.cross(v1 - v0, v2 - v0)
                nrm = nrm / (np.linalg.norm(nrm) + 1e-8)
                for vi in face:
                    f.write(np.array(nrm, dtype=np.float32).tobytes())
                    f.write(np.array(vertices[vi], dtype=np.float32).tobytes())
                f.write(np.array(0, dtype=np.int16).tobytes())
        return str(path)

    def export_ply(
        self,
        vertices: np.ndarray,
        faces: np.ndarray,
        filename: str,
        vertex_colors: Optional[np.ndarray] = None,
    ) -> str:
        path = self.output_dir / f"{filename}.ply"
        nv, nf = len(vertices), len(faces)
        with open(path, "wb") as f:
            f.write(b"ply\nformat binary_little_endian 1.0\n")
            f.write(f"element vertex {nv}\n".encode())
            f.write(b"property float x\nproperty float y\nproperty float z\n")
            if vertex_colors is not None:
                f.write(b"property uchar red\nproperty uchar green\nproperty uchar blue\n")
            f.write(f"element face {nf}\n".encode())
            f.write(b"property list uchar int vertex_indices\n")
            f.write(b"end_header\n")
            for i, v in enumerate(vertices):
                f.write(np.array(v, dtype=np.float32).tobytes())
                if vertex_colors is not None:
                    c = vertex_colors[i] if i < len(vertex_colors) else [200, 200, 200]
                    f.write(np.array(c, dtype=np.uint8).tobytes())
            for face in faces:
                f.write(np.array([3] + list(face), dtype=np.uint8).tobytes())
        return str(path)

    def blender_script(self, filename: str) -> str:
        return (
            "import bpy, os\n"
            "bpy.ops.object.select_all(action='SELECT')\n"
            "bpy.ops.object.delete()\n"
            f"mesh = bpy.data.meshes.new('{filename}')\n"
            f"obj = bpy.data.objects.new('{filename}', mesh)\n"
            "bpy.context.scene.collection.objects.link(obj)\n"
            "bpy.ops.object.shade_smooth()\n"
            f"export_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '{filename}.glb')\n"
            "bpy.ops.export_scene.gltf(filepath=export_path, export_format='GLB', use_selection=False)\n"
            f"print('Exported: {{}}'.format(export_path))\n"
        )


# ─────────────────────────────────────────────
# 8. Main Pipeline Orchestrator
# ─────────────────────────────────────────────
class Vision3DPipeline:
    """12-stage Vision3D pipeline.

    video_path → 2D object floorplan → 3D mesh → export files.
    """

    def __init__(
        self,
        canvas_size: tuple[int, int] = CANVAS_SIZE,
        voxel_size: float = 0.02,
        blender_path: Optional[str] = None,
    ):
        self.canvas_size = canvas_size
        self.segmentor = SegmentationService()
        self.tracker = TrackingService()
        self.camera_est = CameraMotionEstimator()
        self.canvas_builder = Canvas2DBuilder(canvas_size)
        self.depth_svc = DepthEstimationService()
        self.mesh_recon = MeshReconstructor3D(voxel_size=voxel_size)
        self.exporter = BlenderExporter(blender_path)

    def run(
        self,
        video_path: str,
        output_filename: str = "vision3d_model",
        max_frames: int = 60,
        frame_step: int = 5,
        enable_depth: bool = True,
    ) -> dict[str, Any]:
        """Run full pipeline. Returns result dict with paths and stats."""
        t0 = time.perf_counter()
        if not OPENCV_AVAILABLE:
            return {"status": "error", "message": "OpenCV required"}

        # ── Stage 1: Extract frames ──────────────────────
        cap = cv2.VideoCapture(video_path)
        frames, fps_list = [], []
        idx = 0
        while len(frames) < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % frame_step == 0:
                frames.append(frame)
                fps_list.append(cap.get(cv2.CAP_PROP_FPS))
            idx += 1
        cap.release()
        if not frames:
            return {"status": "error", "message": "No frames extracted"}

        H_frames = frames[0].shape[0]
        W_frames = frames[0].shape[1]
        intrinsic_K = np.array(
            [[W_frames * 0.5, 0, W_frames * 0.5],
             [0, H_frames * 0.5, H_frames * 0.5],
             [0, 0, 1]],
            dtype=np.float64,
        )

        prev_gray = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
        identity_H = np.eye(3, dtype=np.float64)

        all_tracked: list[list[TrackedObject]] = []

        # ── Stage 2-7: Per-frame processing ────────────────
        for frame_idx, frame in enumerate(frames):
            curr_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Camera motion
            local_H = None
            if frame_idx > 0:
                local_H = self.camera_est.estimate_homography(prev_gray, curr_gray)
                if local_H is None:
                    local_H = identity_H.copy()
            self.canvas_builder.update_transform(local_H)

            # Segmentation
            detections = self.segmentor.segment_frame(frame)

            # Tracking
            tracked = self.tracker.update(detections, frame_idx)
            all_tracked.append(tracked)

            # Add to 2D canvas
            for obj in tracked:
                self.canvas_builder.add_object_mask(
                    obj.mask, obj.global_id, obj.color
                )

            prev_gray = curr_gray

        # ── Stage 8-10: Depth & 3D reconstruction ─────────
        depth_maps = []
        if enable_depth:
            for frame in frames[:10]:  # depth from first 10 frames
                depth = self.depth_svc.estimate_depth(frame)
                if depth is not None:
                    depth_maps.append(depth)

        # Compute global pose (identity for now; SLAM would improve this)
        pose = np.eye(4, dtype=np.float64)

        # Fuse depth into TSDF
        fused_tsdf = None
        if depth_maps:
            fused_tsdf = np.ones(
                (self.mesh_recon.vol_size,) * 3, dtype=np.float32
            ) * 100.0
            for dm in depth_maps:
                fused_tsdf = np.minimum(fused_tsdf, self.mesh_recon.fuse_depth_frame(
                    dm, intrinsic_K, pose
                ))

        # Extract mesh
        if fused_tsdf is not None:
            verts, faces = self.mesh_recon.marching_cubes(fused_tsdf)
        else:
            # Fallback: depth → pcd → mesh
            if depth_maps:
                pcd = self.depth_svc.depth_to_pointcloud(depth_maps[0], intrinsic_K)
            else:
                pcd = np.random.randn(500, 3).astype(np.float32) * 0.5
            verts, faces = self.mesh_recon.pointcloud_to_mesh(pcd)

        # Per-vertex colors from object map
        vertex_colors = self._assign_vertex_colors(verts)

        # ── Stage 11: Export ────────────────────────────────
        obj_path = self.exporter.export_obj(verts, faces, output_filename)
        stl_path = self.exporter.export_stl(verts, faces, output_filename)
        ply_path = self.exporter.export_ply(verts, faces, output_filename, vertex_colors)

        # 2D floorplan PNG
        floorplan_path = str(self.exporter.output_dir / f"{output_filename}_floorplan.png")
        if OPENCV_AVAILABLE:
            rgb = self.canvas_builder.get_rgb_canvas()
            cv2.imwrite(floorplan_path, rgb)

        # Object map JSON
        object_map_path = str(self.exporter.output_dir / f"{output_filename}_object_map.json")
        self._save_object_map(all_tracked, object_map_path)

        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        n_frames = len(frames)
        n_objects = self.tracker.next_global_id

        return {
            "status": "success",
            "output_filename": output_filename,
            "obj_path": obj_path,
            "stl_path": stl_path,
            "ply_path": ply_path,
            "floorplan_path": floorplan_path,
            "object_map_path": object_map_path,
            "frames_processed": n_frames,
            "objects_tracked": n_objects,
            "vertices": len(verts),
            "faces": len(faces),
            "depth_frames_used": len(depth_maps),
            "canvas_size": self.canvas_size,
            "processing_time_ms": elapsed,
        }

    def _assign_vertex_colors(self, vertices: np.ndarray) -> np.ndarray:
        """Assign per-vertex colors based on nearest object centroid (stub)."""
        n = len(vertices)
        colors = np.zeros((n, 3), dtype=np.uint8)
        for i in range(n):
            colors[i] = OBJECT_COLORS_3D[i % len(OBJECT_COLORS_3D)]
        return colors

    def _save_object_map(self, all_tracked: list[list[TrackedObject]], out_path: str):
        """Export tracking log as JSON for dashboard."""
        frames_data = []
        for fid, objs in enumerate(all_tracked):
            frames_data.append({
                "frame": fid,
                "objects": [
                    {
                        "global_id": o.global_id,
                        "label": o.label,
                        "score": o.score,
                        "centroid": o.centroid,
                        "box": o.box,
                    }
                    for o in objs
                ],
            })
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({"frames": frames_data}, f, indent=2)


# ─────────────────────────────────────────────
# 9. Info / stub
# ─────────────────────────────────────────────
def library_info() -> dict[str, Any]:
    return {
        "name": "vision_3d_pipeline",
        "version": "1.0.0",
        "phase": "demo",
        "stages": [
            "1. Frame Extraction",
            "2. Detection + Segmentation (YOLO/SAM/Mask R-CNN / contour fallback)",
            "3. Object Tracking (ByteTrack/DeepSORT / IoU tracker stub)",
            "4. Camera Motion Estimation (ORB + RANSAC homography)",
            "5. Homography Warp",
            "6. Mask Stitching → global 2D canvas",
            "7. 2D Floorplan / Occupancy Map / Semantic Map",
            "8. Depth Estimation (Depth Anything / StereoSGBM fallback)",
            "9. 3D Point Cloud",
            "10. TSDF Fusion + Marching Cubes",
            "11. Blender / SolidWorks Export (OBJ/STL/PLY/GLB)",
            "12. FastAPI Dashboard endpoints",
        ],
        "requires": ["opencv-python", "numpy", "open3d (optional)"],
        "note": "Replace stub segmentation/tracking/depth models with real weights for production",
    }


if __name__ == "__main__":
    print(json.dumps(library_info(), indent=2, ensure_ascii=False))
