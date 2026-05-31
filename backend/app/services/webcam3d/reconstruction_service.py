import cv2
import numpy as np
import open3d as o3d

from app.services.webcam3d.config import FRAME_DIR


def load_frames(video_id: str, max_frames: int):
    """Load previously extracted jpg frames."""
    frame_dir = FRAME_DIR / video_id
    if not frame_dir.exists():
        raise FileNotFoundError("Frame directory not found. Extract frames first.")

    frame_paths = sorted(frame_dir.glob("*.jpg"))[:max_frames]
    frames = []
    for path in frame_paths:
        img = cv2.imread(str(path))
        if img is not None:
            frames.append(img)

    if len(frames) < 2:
        raise RuntimeError("At least two frames are required for reconstruction.")
    return frames


def build_intrinsic_matrix(width: int, height: int):
    """
    Build approximate camera intrinsic matrix K.

    K = [[fx, 0, cx],
         [0, fy, cy],
         [0,  0,  1]]

    fx/fy: approximate focal length in pixels.
    cx/cy: optical center, approximated as image center.
    For accurate reconstruction, replace this with calibrated webcam values.
    """
    fx = 0.9 * width
    fy = 0.9 * width
    cx = width / 2
    cy = height / 2
    return np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=np.float64)


def detect_and_match_features(img1, img2, feature_type: str):
    """
    Detect and match visual feature points between two frames.

    SIFT: better invariance and accuracy, slower.
    ORB: faster and free, but less stable for difficult scenes.
    Lowe ratio test removes ambiguous matches.
    """
    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    if feature_type.upper() == "SIFT":
        try:
            detector = cv2.SIFT_create()
            norm_type = cv2.NORM_L2
        except Exception:
            detector = cv2.ORB_create(nfeatures=3000)
            norm_type = cv2.NORM_HAMMING
    else:
        detector = cv2.ORB_create(nfeatures=3000)
        norm_type = cv2.NORM_HAMMING

    kp1, des1 = detector.detectAndCompute(gray1, None)
    kp2, des2 = detector.detectAndCompute(gray2, None)
    if des1 is None or des2 is None:
        return None, None, 0

    matcher = cv2.BFMatcher(norm_type)
    raw_matches = matcher.knnMatch(des1, des2, k=2)

    good_matches = []
    for pair in raw_matches:
        if len(pair) < 2:
            continue
        m, n = pair
        if m.distance < 0.75 * n.distance:
            good_matches.append(m)

    if len(good_matches) < 8:
        return None, None, len(good_matches)

    pts1 = np.float32([kp1[m.queryIdx].pt for m in good_matches])
    pts2 = np.float32([kp2[m.trainIdx].pt for m in good_matches])
    return pts1, pts2, len(good_matches)


def triangulate_points(pts1, pts2, K):
    """
    Estimate relative camera motion and triangulate 3D points.

    Essential Matrix E describes epipolar geometry between two calibrated views.
    RANSAC rejects wrong matches/outliers.
    recoverPose decomposes E into relative rotation R and translation t.
    triangulatePoints intersects two camera rays to recover 3D points.
    """
    E, mask = cv2.findEssentialMat(pts1, pts2, K, method=cv2.RANSAC, prob=0.999, threshold=1.0)
    if E is None:
        return np.empty((0, 3)), 0

    _, R, t, pose_mask = cv2.recoverPose(E, pts1, pts2, K)
    P1 = K @ np.hstack([np.eye(3), np.zeros((3, 1))])
    P2 = K @ np.hstack([R, t])

    pts4d = cv2.triangulatePoints(P1, P2, pts1.T, pts2.T)
    pts3d = (pts4d[:3] / pts4d[3]).T
    pts3d = pts3d[np.isfinite(pts3d).all(axis=1)]
    return pts3d, len(pts3d)


def reconstruct_sparse_pointcloud(video_id: str, feature_type: str, max_frames: int, voxel_size: float):
    """
    MVP sparse SfM-style reconstruction.

    Limitations:
    - Pairwise points are accumulated without global bundle adjustment.
    - Scale is arbitrary, not real-world units.
    - Works best with textured, matte objects and smooth camera motion.
    """
    frames = load_frames(video_id, max_frames)
    height, width = frames[0].shape[:2]
    K = build_intrinsic_matrix(width, height)

    all_points = []
    total_matches = 0

    for i in range(len(frames) - 1):
        pts1, pts2, match_count = detect_and_match_features(frames[i], frames[i + 1], feature_type)
        total_matches += match_count
        if pts1 is None or pts2 is None:
            continue

        pts3d, point_count = triangulate_points(pts1, pts2, K)
        if point_count > 0:
            all_points.append(pts3d)

    if not all_points:
        raise RuntimeError("No 3D points reconstructed. Try better lighting, more texture, or slower camera motion.")

    points = np.vstack(all_points)
    distance = np.linalg.norm(points, axis=1)
    points = points[distance < np.percentile(distance, 95)]

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)
    pcd = pcd.voxel_down_sample(voxel_size=voxel_size)
    pcd, _ = pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)
    pcd.estimate_normals()

    return pcd, {
        "frame_count": len(frames),
        "match_count": total_matches,
        "point_count": len(pcd.points),
    }

# TODO:
# - Replace pairwise accumulation with global camera trajectory.
# - Add COLMAP mode for robust SfM.
# - Add MiDaS/ZoeDepth depth mode.
# - Add ArUco marker pose stabilization.
