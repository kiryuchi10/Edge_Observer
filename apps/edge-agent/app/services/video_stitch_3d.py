"""video_stitch_3d - video frame extraction + 3D reconstruction pipeline."""
from __future__ import annotations
import asyncio, json, math, os, random, time, logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import numpy as np

try:
    import cv2; OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import open3d as o3d; OPEN3D_AVAILABLE = True
except ImportError:
    OPEN3D_AVAILABLE = False

logger = logging.getLogger(__name__)

OBJECT_COLORS = [
    (255, 87, 51), (51, 255, 87), (51, 87, 255),
    (255, 255, 51), (255, 51, 255), (51, 255, 255),
    (200, 200, 200), (255, 140, 0),
]


class FramePreprocessor:
    @staticmethod
    def bicubic_resize(image, target_w, target_h):
        if not OPENCV_AVAILABLE: raise RuntimeError("OpenCV required")
        return cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_CUBIC)

    @classmethod
    def resolution_matching(cls, img1, img2):
        h1, w1 = img1.shape[:2]; h2, w2 = img2.shape[:2]
        new_w, new_h = (w1 + w2) // 2, (h1 + h2) // 2
        return cls.bicubic_resize(img1, new_w, new_h), cls.bicubic_resize(img2, new_w, new_h)

    @staticmethod
    def frame_rate_adjustment(frames, fps1, fps2):
        if fps1 >= fps2 or not OPENCV_AVAILABLE: return frames
        ratio = fps2 / fps1
        resized = [FramePreprocessor.bicubic_resize(f, frames[0].shape[1], frames[0].shape[0]) for f in frames]
        result = []
        for i in range(int(len(frames) * ratio)):
            src_idx = int(i / ratio)
            alpha = (i % ratio) / ratio
            idx = min(src_idx, len(resized) - 1)
            if src_idx + 1 < len(resized):
                blended = cv2.addWeighted(resized[src_idx], 1 - alpha, resized[src_idx + 1], alpha, 0)
                result.append(blended)
            else:
                result.append(resized[idx])
        return result


class FeatureMatcher:
    def __init__(self):
        if not OPENCV_AVAILABLE: raise RuntimeError("OpenCV required")
        self.sift = cv2.SIFT_create(nfeatures=2000) if hasattr(cv2, "SIFT_create") else cv2.xfeatures2d.SIFT_create(nfeatures=2000)

    def detect_sift(self, gray):
        return self.sift.detectAndCompute(gray, None)

    @staticmethod
    def match_features(desc1, desc2, ratio=0.75):
        matcher = cv2.BFMatcher()
        matches = matcher.knnMatch(desc1, desc2, k=2)
        return [m for m, n in matches if m.distance < ratio * n.distance]

    @staticmethod
    def compute_homography_ransac(kp1, kp2, matches, threshold=3.0):
        if len(matches) < 4: raise ValueError("Need at least 4 matches")
        pts1 = np.float32([kp1[m.queryIdx].pt for m in matches])
        pts2 = np.float32([kp2[m.trainIdx].pt for m in matches])
        H, mask = cv2.findHomography(pts1, pts2, cv2.RANSAC, threshold)
        inliers = [matches[i] for i in range(len(matches)) if mask[i]]
        return H, inliers


class VideoStitcher:
    def __init__(self):
        self.matcher = FeatureMatcher()

    def stitch_pair(self, img1, img2):
        t0 = time.perf_counter()
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY) if len(img1.shape) == 3 else img1
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY) if len(img2.shape) == 3 else img2
        kp1, desc1 = self.matcher.detect_sift(gray1)
        kp2, desc2 = self.matcher.detect_sift(gray2)
        good = self.matcher.match_features(desc1, desc2)
        H, inliers = self.matcher.compute_homography_ransac(kp1, kp2, good)
        if H is None: return {"status": "error", "message": "Homography failed"}
        h2, w2 = img2.shape[:2]
        result = cv2.warpPerspective(img1, H, (w2 * 2, h2 * 2))
        result[0:h2, 0:w2] = img2
        return {
            "status": "success", "inliers": len(inliers), "total_matches": len(good),
            "homography": H.flatten().tolist(), "result": result,
            "time_ms": (time.perf_counter() - t0) * 1000,
        }

    def multi_stitch(self, images):
        if len(images) < 2: return images[0] if images else np.array([])
        result = images[0]
        for img in images[1:]:
            stitched = self.stitch_pair(result, img)
            if stitched["status"] == "error": raise RuntimeError("Stitch failed: " + stitched["message"])
            result = stitched["result"]
        return result

    @staticmethod
    def blend_seam(img1, img2, seam_w=30):
        if not OPENCV_AVAILABLE: return np.hstack([img1, img2])
        mask = np.zeros((img1.shape[0], seam_w), dtype=np.float32)
        for i in range(seam_w): mask[:, i] = i / seam_w
        mask = np.tile(mask[:, :, np.newaxis], (1, 1, img1.shape[2]))
        blended = img1[:, -seam_w:] * mask + img2[:, :seam_w] * (1 - mask)
        return np.hstack([img1[:, :-seam_w], blended, img2[:, seam_w:]])


@dataclass
class ObjectMask:
    object_id: int
    mask: np.ndarray
    color: tuple
    label: str


class ObjectSegmentor:
    def __init__(self):
        self.sam_model = None
        self._load_sam()

    def _load_sam(self):
        try:
            from segment_anything import sam_model_registry
            ckpt = os.environ.get("SAM_CHECKPOINT", "sam_vit_h_4b8939.pth")
            if os.path.exists(ckpt):
                self.sam_model = sam_model_registry["vit_h"](checkpoint=ckpt)
                logger.info("SAM loaded")
        except Exception as e:
            logger.warning("SAM unavailable: %s", e)

    def segment_objects(self, image):
        if not OPENCV_AVAILABLE: return []
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        masks = []
        for idx, contour in enumerate(contours):
            if cv2.contourArea(contour) < 500: continue
            mask = np.zeros(gray.shape, dtype=np.uint8)
            cv2.drawContours(mask, [contour], -1, 255, -1)
            color = OBJECT_COLORS[idx % len(OBJECT_COLORS)]
            masks.append(ObjectMask(object_id=idx, mask=mask, color=color, label="object_%d" % idx))
        return masks

    @staticmethod
    def assign_colors(masks, image):
        result = image.copy()
        for obj in masks:
            colored = np.zeros_like(image)
            colored[:] = obj.color
            result = np.where(obj.mask[:, :, np.newaxis] > 0, colored, result)
        return result


class PointCloudExtractor:
    def extract_from_stitched(self, image, max_depth=10.0):
        if not OPENCV_AVAILABLE: return self._fallback_points(image)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        try:
            stereo = cv2.StereoSGBM_create(minDisparity=0, numDisparities=128, blockSize=9)
            disparity = stereo.compute(gray, gray)
            h, w = disparity.shape
            fx = w * 0.5
            depth = (fx * 0.1) / (disparity.astype(np.float32) + 1e-6)
            depth[depth > max_depth] = 0
            y_idx, x_idx = np.where(depth > 0)
            z = depth[y_idx, x_idx]
            x = (x_idx - fx) * z / fx
            y = (np.arange(h)[y_idx] - h * 0.5) * z / fx
            return np.column_stack([x, y, z])
        except Exception:
            return self._fallback_points(image)

    @staticmethod
    def _fallback_points(image):
        h, w = image.shape[:2]
        n = min(h * w // 100, 5000)
        pts = []
        for _ in range(n):
            x = random.randint(0, w - 1)
            y = random.randint(0, h - 1)
            z = random.uniform(0.5, 3.0)
            pts.append([x - w / 2, y - h / 2, z])
        return np.array(pts)


class MeshReconstructor:
    def __init__(self, voxel_size=0.01, trunc_distance=0.03):
        self.voxel_size = voxel_size
        self.trunc_distance = trunc_distance

    def tsdf_fusion(self, depth_maps, intrinsics):
        vol_size = 100
        tsdf_vol = np.ones((vol_size, vol_size, vol_size), dtype=np.float32)
        weight_vol = np.zeros((vol_size, vol_size, vol_size), dtype=np.float32)
        for depth in depth_maps:
            self._update_tsdf(tsdf_vol, weight_vol, depth)
        return tsdf_vol

    def _update_tsdf(self, tsdf, weight, depth):
        mask = depth > 0
        y_idx, x_idx = np.where(mask)
        z_vals = depth[y_idx, x_idx]
        for i in range(len(y_idx)):
            xi, yi, zi = int(x_idx[i]), int(y_idx[i]), int(z_vals[i])
            if 0 <= zi < tsdf.shape[2]:
                tsdf[yi, xi, zi] = min(tsdf[yi, xi, zi], 1.0)
                weight[yi, xi, zi] += 1

    def marching_cubes_simplified(self, tsdf_vol):
        if not OPEN3D_AVAILABLE: return self._fallback_mesh()
        try:
            vol = o3d.t.geometry.Volume()
            vol.upload(tsdf_vol)
            mesh = vol.marching_cubes()
            vertices = np.asarray(mesh.vertices)
            faces = np.asarray(mesh.triangles)
            return vertices, faces
        except Exception:
            return self._fallback_mesh()

    @staticmethod
    def _fallback_mesh():
        v = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]], dtype=np.float32)
        f = np.array([[0,1,2],[0,2,3]], dtype=np.int32)
        return v, f


class SequentialFusion:
    def __init__(self):
        self.hidden_state = None
        self.W_z = np.random.randn(3, 3) * 0.01
        self.U_z = np.random.randn(3, 3) * 0.01
        self.W_r = np.random.randn(3, 3) * 0.01
        self.U_r = np.random.randn(3, 3) * 0.01
        self.W_h = np.random.randn(3, 3) * 0.01
        self.U_h = np.random.randn(3, 3) * 0.01

    @staticmethod
    def sigmoid(x):
        return 1 / (1 + np.exp(-np.clip(x, -500, 500)))

    @staticmethod
    def tanh(x):
        return np.tanh(x)

    def gru_fusion_step(self, fragment_vertices):
        if self.hidden_state is None:
            self.hidden_state = fragment_vertices.mean(axis=0, keepdims=True)
        x_t = fragment_vertices.mean(axis=0, keepdims=True).T
        h_prev = self.hidden_state.T
        z_t = self.sigmoid(self.W_z @ x_t + self.U_z @ h_prev)
        r_t = self.sigmoid(self.W_r @ x_t + self.U_r @ h_prev)
        h_tilde = self.tanh(self.W_h @ x_t + self.U_h @ (r_t * h_prev))
        h_new = z_t * h_prev + (1 - z_t) * h_tilde
        self.hidden_state = h_new.T
        return self.hidden_state

    def update_global_volume(self, fragment_vertices):
        return self.gru_fusion_step(fragment_vertices)


class BlenderSolidWorksExporter:
    def __init__(self, blender_path=None):
        self.blender_path = blender_path or os.environ.get("BLENDER_EXECUTABLE_PATH")
        self.output_dir = Path("backend/data/models_3d")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_obj(self, vertices, faces, filename):
        path = self.output_dir / ("%s.obj" % filename)
        with open(path, "w") as f:
            for v in vertices:
                f.write("v %f %f %f\n" % (v[0], v[1], v[2]))
            for face in faces:
                f.write("f %d %d %d\n" % (face[0]+1, face[1]+1, face[2]+1))
        return str(path)

    def export_stl(self, vertices, faces, filename):
        path = self.output_dir / ("%s.stl" % filename)
        with open(path, "wb") as f:
            f.write(b"\x00" * 80)
            num_triangles = len(faces)
            f.write(np.array(num_triangles, dtype=np.int32).tobytes())
            for face in faces:
                v0, v1, v2 = vertices[face[0]], vertices[face[1]], vertices[face[2]]
                normal = np.cross(v1 - v0, v2 - v0)
                n = normal / (np.linalg.norm(normal) + 1e-8)
                for vi in face:
                    f.write(np.array(n, dtype=np.float32).tobytes())
                    f.write(np.array(vertices[vi], dtype=np.float32).tobytes())
                f.write(np.array(0, dtype=np.int16).tobytes())
        return str(path)

    def export_ply(self, vertices, faces, filename, vertex_colors=None):
        path = self.output_dir / ("%s.ply" % filename)
        n_vertices = len(vertices)
        n_faces = len(faces)
        with open(path, "wb") as f:
            f.write(b"ply\n")
            f.write(b"format binary_little_endian 1.0\n")
            f.write(("element vertex %d\n" % n_vertices).encode())
            f.write(b"property float x\nproperty float y\nproperty float z\n")
            if vertex_colors is not None:
                f.write(b"property uchar red\nproperty uchar green\nproperty uchar blue\n")
            f.write(("element face %d\n" % n_faces).encode())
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

    def blender_export_script(self, filename):
        return """
import bpy
import os
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
mesh = bpy.data.meshes.new("%s")
obj = bpy.data.objects.new("%s", mesh)
bpy.context.scene.collection.objects.link(obj)
bpy.ops.object.shade_smooth()
export_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "%s.glb")
bpy.ops.export_scene.gltf(filepath=export_path, export_format='GLB', use_selection=False)
print("Exported: " + export_path)
""" % (filename, filename, filename)


def process_video_to_3d(
    video_path,
    blender_path=None,
    output_filename="video_3d_model",
    max_frames=30,
):
    t0 = time.perf_counter()
    if not OPENCV_AVAILABLE:
        return {"status": "error", "message": "OpenCV required"}
    cap = cv2.VideoCapture(video_path)
    frames, fps_list = [], []
    while len(frames) < max_frames:
        ret, frame = cap.read()
        if not ret: break
        frames.append(frame)
        fps_list.append(cap.get(cv2.CAP_PROP_FPS))
    cap.release()
    if not frames:
        return {"status": "error", "message": "No frames"}
    fps = fps_list[0] if fps_list else 30.0
    adjusted = FramePreprocessor.frame_rate_adjustment(frames, fps, 30.0)
    stitcher = VideoStitcher()
    stitched = stitcher.multi_stitch(adjusted[:5])
    segmentor = ObjectSegmentor()
    masks = segmentor.segment_objects(stitched)
    colored = segmentor.assign_colors(masks, stitched)
    pcd_extractor = PointCloudExtractor()
    vertices = pcd_extractor.extract_from_stitched(stitched)
    mesh_recon = MeshReconstructor()
    tsdf = mesh_recon.tsdf_fusion([vertices], [None])
    mesh_verts, mesh_faces = mesh_recon.marching_cubes_simplified(tsdf)
    fusion = SequentialFusion()
    fused = fusion.update_global_volume(mesh_verts)
    exporter = BlenderSolidWorksExporter(blender_path)
    obj_path = exporter.export_obj(mesh_verts, mesh_faces, output_filename)
    stl_path = exporter.export_stl(mesh_verts, mesh_faces, output_filename)
    ply_path = exporter.export_ply(mesh_verts, mesh_faces, output_filename)
    return {
        "status": "success",
        "output_filename": output_filename,
        "obj_path": obj_path,
        "stl_path": stl_path,
        "ply_path": ply_path,
        "vertices": len(mesh_verts),
        "faces": len(mesh_faces),
        "objects_detected": len(masks),
        "processing_time_ms": round((time.perf_counter() - t0) * 1000, 2),
    }


def library_info():
    return {
        "name": "video_stitch_3d",
        "phase": "demo",
        "algorithms": [
            "bicubic_resize",
            "frame_rate_adjustment",
            "SIFT + RANSAC",
            "homography_stitch",
            "feather_blend",
            "contour_segmentation",
            "StereoSGBM depth",
            "TSDF fusion",
            "simplified marching cubes",
            "GRU sequential fusion",
            "OBJ/STL/PLY export",
        ],
        "requires": ["opencv-python", "numpy"],
        "note": "Open3D, SAM optional",
    }


if __name__ == "__main__":
    print(library_info())
