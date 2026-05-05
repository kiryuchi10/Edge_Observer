"""Structure-from-Motion style two-view geometry (OpenCV) + optional Open3D point cloud."""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None  # type: ignore[assignment]


def sfm_opencv_available() -> bool:
    return cv2 is not None


def open3d_available() -> bool:
    try:
        import open3d  # noqa: F401

        return True
    except ImportError:
        return False


class SfMReconstruction:
    """Matches EDGE_READER_DEEP_LEARNING_MODELS.md SfM section (safe X-ray alternative narrative)."""

    def __init__(self) -> None:
        if cv2 is None:
            raise RuntimeError("OpenCV required — pip install opencv-python-headless")
        self.sift = cv2.SIFT_create()
        self.bf_matcher = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)

    def extract_features(self, image: np.ndarray) -> tuple[list, Optional[np.ndarray]]:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        kp, des = self.sift.detectAndCompute(gray, None)
        return kp, des

    def match_features(
        self,
        des1: np.ndarray,
        des2: np.ndarray,
        ratio_threshold: float = 0.7,
    ) -> list:
        matches = self.bf_matcher.knnMatch(des1, des2, k=2)
        good: list = []
        for pair in matches:
            if len(pair) != 2:
                continue
            m, n = pair
            if m.distance < ratio_threshold * n.distance:
                good.append(m)
        return good

    def compute_fundamental_matrix(
        self,
        kp1: list,
        kp2: list,
        matches: list,
    ) -> tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        if len(matches) < 8:
            return None, None
        src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
        F, mask = cv2.findFundamentalMat(src_pts, dst_pts, cv2.FM_RANSAC, 1.0, 0.99)
        return F, mask

    def reconstruct_3d_points(
        self,
        images: list[np.ndarray],
        camera_matrix: np.ndarray,
        num_images: Optional[int] = None,
    ) -> np.ndarray:
        if num_images is None:
            num_images = len(images)
        images = images[:num_images]
        features: list[tuple] = []
        for image in images:
            kp, des = self.extract_features(image)
            if des is None:
                continue
            features.append((kp, des))

        cloud_points: list = []
        for i in range(len(features) - 1):
            kp1, des1 = features[i]
            kp2, des2 = features[i + 1]
            matches = self.match_features(des1, des2)
            if len(matches) < 10:
                continue

            F, _mask = self.compute_fundamental_matrix(kp1, kp2, matches)
            if F is None:
                continue

            E = camera_matrix.T @ F @ camera_matrix
            pts1 = np.float32([kp1[m.queryIdx].pt for m in matches])
            pts2 = np.float32([kp2[m.trainIdx].pt for m in matches])
            _, R, t, _ = cv2.recoverPose(E, pts1, pts2, camera_matrix)

            proj_mat1 = camera_matrix @ np.hstack([np.eye(3), np.zeros((3, 1))])
            proj_mat2 = camera_matrix @ np.hstack([R, t])

            src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).T
            dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).T
            points_4d = cv2.triangulatePoints(proj_mat1, proj_mat2, src_pts, dst_pts)
            points_3d = (points_4d[:3] / points_4d[3]).T
            cloud_points.extend(points_3d)

        return np.array(cloud_points) if cloud_points else np.zeros((0, 3))

    def create_point_cloud(self, points_3d: np.ndarray) -> Any | None:
        if not open3d_available():
            return None
        import open3d as o3d

        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(points_3d)
        pcd, _ = pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)
        return pcd

    def reconstruct_mesh(self, pcd: Any) -> Any | None:
        if pcd is None or not open3d_available():
            return None
        import open3d as o3d

        pcd.estimate_normals(
            search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=100, max_nn=30)
        )
        radii = o3d.utility.DoubleVector([100, 200, 300])
        mesh = o3d.geometry.TriangleMesh.create_from_point_cloud_ball_pivoting(pcd, radii)
        mesh.remove_degenerate_triangles()
        mesh.remove_unreferenced_vertices()
        return mesh
