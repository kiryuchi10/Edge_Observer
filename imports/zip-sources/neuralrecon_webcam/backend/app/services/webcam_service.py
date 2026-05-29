"""
backend/app/services/webcam_service.py
─────────────────────────────────────────────────────────────────────────────
Captures frames from a USB/built-in webcam, estimates camera poses using
ORB feature tracking (lightweight SLAM-lite), buffers N_VIEWS frames into
a "fragment", and emits each fragment to the reconstruction worker.

Architecture:
  WebcamCapture (thread)
    └─ reads frames at target FPS via OpenCV VideoCapture
    └─ runs ORB + BFMatcher + PnP per frame → 4×4 pose matrix
    └─ buffers frames into FragmentBuffer
    └─ when buffer full → emits Fragment(imgs, poses, intrinsics)

Fragment → NeuralReconWorker
  └─ MnasMulti 2D FPN features
  └─ back_project to 3D voxel volume
  └─ SPVCNN sparse conv
  └─ ConvGRU incremental fusion
  └─ TSDF → marching_cubes → .ply

Camera pose estimation uses ORB keypoints + essential matrix decomposition
(monocular SLAM-lite). For better poses: plug in ORB-SLAM3 or COLMAP via
subprocess, or use an RGBD camera (RealSense / OAK-D) and pass depth.
"""

import asyncio
import time
import threading
import uuid
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Deque, List, Optional, Tuple

import cv2
import numpy as np

from app.core.config import settings


# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class CapturedFrame:
    """One webcam frame with its associated camera pose."""
    frame_id:   int
    timestamp:  float
    image:      np.ndarray          # (H, W, 3) uint8 BGR
    pose:       np.ndarray          # (4, 4) float32  world → camera
    intrinsics: np.ndarray          # (3, 3) float32  camera intrinsics K
    blur_score: float               # Laplacian variance — higher = sharper


@dataclass
class Fragment:
    """N_VIEWS consecutive frames ready for NeuralRecon inference."""
    fragment_id: str
    scene_name:  str
    frames:      List[CapturedFrame]
    vol_origin:  np.ndarray         # (3,) world-space origin of this fragment's volume


# ─────────────────────────────────────────────────────────────────────────────
# Camera intrinsics helper
# ─────────────────────────────────────────────────────────────────────────────

def build_intrinsics(
    fx: float = None, fy: float = None,
    cx: float = None, cy: float = None,
    w:  int = None,   h:  int = None,
) -> np.ndarray:
    """
    Build a 3×3 camera intrinsic matrix K.
    Falls back to settings defaults if parameters not provided.
    Uses principal point = image centre if cx/cy not given.
    """
    fx = fx or settings.FX
    fy = fy or settings.FY
    cx = cx or (w / 2.0 if w else settings.CX)
    cy = cy or (h / 2.0 if h else settings.CY)
    return np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# ORB-based monocular pose tracker
# ─────────────────────────────────────────────────────────────────────────────

class MonocularPoseTracker:
    """
    Lightweight pose estimator using ORB keypoints + 5-point essential matrix.

    This is the same family of algorithms used in early ORB-SLAM, adapted for
    the NeuralRecon webcam pipeline.  For each new frame:
      1. Detect ORB keypoints and compute descriptors.
      2. Match against the previous keyframe using BFMatcher.
      3. Compute essential matrix E via RANSAC.
      4. Recover relative rotation R, translation t.
      5. Accumulate pose: T_world_cam = T_world_prev @ T_prev_cam.

    Scale ambiguity: monocular scale is not metrically correct by default.
    We normalise t to unit length and apply a fixed scale factor based on
    the expected scene size (VOXEL_SIZE × N_VOX).  For metric poses, use
    a depth sensor or known marker.
    """

    def __init__(self, K: np.ndarray, scale_factor: float = 1.0):
        self.K = K
        self.scale_factor = scale_factor

        self.orb = cv2.ORB_create(nfeatures=2000, scaleFactor=1.2, nlevels=8)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)

        # State.
        self.prev_gray:    Optional[np.ndarray] = None
        self.prev_kps:     Optional[list]        = None
        self.prev_descs:   Optional[np.ndarray]  = None
        self.current_pose: np.ndarray            = np.eye(4, dtype=np.float32)  # world→cam

        # Track quality metrics.
        self.n_matches_last: int   = 0
        self.track_quality:  float = 1.0   # 0–1, drops when tracking is poor

    def reset(self):
        """Reset tracker for a new scene."""
        self.prev_gray  = None
        self.prev_kps   = None
        self.prev_descs = None
        self.current_pose = np.eye(4, dtype=np.float32)

    def process(self, frame_bgr: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Process one frame and return (pose_4x4, track_quality).

        pose_4x4:      (4, 4) world→camera transform.
        track_quality: fraction of good matches / total keypoints in [0, 1].
        """
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        kps, descs = self.orb.detectAndCompute(gray, None)

        if self.prev_gray is None or descs is None or self.prev_descs is None:
            # First frame: identity pose.
            self.prev_gray  = gray
            self.prev_kps   = kps
            self.prev_descs = descs
            return self.current_pose.copy(), 1.0

        # Match descriptors with ratio test.
        raw_matches = self.matcher.knnMatch(self.prev_descs, descs, k=2)
        good = [m for m, n in raw_matches if m.distance < 0.75 * n.distance]
        self.n_matches_last = len(good)

        if len(good) < 8:
            # Too few matches — keep last pose.
            self.track_quality = 0.0
            self._update_prev(gray, kps, descs)
            return self.current_pose.copy(), 0.0

        pts_prev = np.float32([self.prev_kps[m.queryIdx].pt for m in good])
        pts_curr = np.float32([kps[m.trainIdx].pt for m in good])

        # Essential matrix + pose recovery.
        E, inlier_mask = cv2.findEssentialMat(
            pts_prev, pts_curr, self.K,
            method=cv2.RANSAC, prob=0.999, threshold=1.0,
        )
        if E is None:
            self._update_prev(gray, kps, descs)
            return self.current_pose.copy(), 0.1

        _, R, t, mask = cv2.recoverPose(E, pts_prev, pts_curr, self.K, mask=inlier_mask)
        n_inliers = int(mask.sum())
        self.track_quality = n_inliers / max(len(good), 1)

        # Apply scale factor (heuristic for monocular scale normalisation).
        t_scaled = t.flatten() * self.scale_factor

        # Build 4×4 relative transform (previous → current camera).
        T_rel = np.eye(4, dtype=np.float32)
        T_rel[:3, :3] = R
        T_rel[:3,  3] = t_scaled

        # Accumulate: T_world_cam_new = T_world_cam_prev @ inv(T_rel)
        self.current_pose = self.current_pose @ np.linalg.inv(T_rel)

        self._update_prev(gray, kps, descs)
        return self.current_pose.copy(), self.track_quality

    def _update_prev(self, gray, kps, descs):
        self.prev_gray  = gray
        self.prev_kps   = kps
        self.prev_descs = descs


# ─────────────────────────────────────────────────────────────────────────────
# Frame quality filter
# ─────────────────────────────────────────────────────────────────────────────

def blur_score(frame_bgr: np.ndarray) -> float:
    """Laplacian variance — higher = sharper. Threshold ≈ 100."""
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def is_frame_usable(frame_bgr: np.ndarray, min_blur: float = 80.0) -> bool:
    """Reject overly blurred frames before adding to fragment buffer."""
    return blur_score(frame_bgr) >= min_blur


# ─────────────────────────────────────────────────────────────────────────────
# Webcam capture service
# ─────────────────────────────────────────────────────────────────────────────

class WebcamCaptureService:
    """
    Background thread that:
      1. Opens a webcam via OpenCV VideoCapture.
      2. Estimates camera pose per frame using MonocularPoseTracker.
      3. Buffers frames into overlapping fragments of size N_VIEWS.
      4. Calls `on_fragment(Fragment)` callback when a fragment is ready.
      5. Exposes the latest BGR frame for MJPEG streaming to the dashboard.

    Usage:
        svc = WebcamCaptureService(camera_index=0, on_fragment=my_callback)
        svc.start()
        ...
        svc.stop()
    """

    def __init__(
        self,
        camera_index: int = 0,
        on_fragment:  Callable[[Fragment], None] = None,
        n_views:      int   = None,
        overlap:      int   = None,
        target_fps:   float = 10.0,
        scene_name:   str   = "webcam_scene",
    ):
        self.camera_index = camera_index
        self.on_fragment  = on_fragment
        self.n_views      = n_views or settings.N_VIEWS
        self.overlap      = overlap or settings.FRAGMENT_OVERLAP
        self.target_fps   = target_fps
        self.scene_name   = scene_name

        self.K = build_intrinsics(
            w=settings.IMG_W, h=settings.IMG_H,
        )
        # Heuristic scale: half the diagonal of the expected scene volume.
        scene_diag = (
            (settings.N_VOX[0] ** 2 + settings.N_VOX[1] ** 2 + settings.N_VOX[2] ** 2) ** 0.5
            * settings.VOXEL_SIZE
        )
        self.tracker = MonocularPoseTracker(self.K, scale_factor=scene_diag / 50.0)

        # Shared state.
        self._frame_buffer: Deque[CapturedFrame] = deque()
        self._latest_bgr:   Optional[np.ndarray] = None
        self._running       = False
        self._thread:       Optional[threading.Thread] = None
        self._frame_counter = 0
        self._fragment_counter = 0

        # Statistics exposed to dashboard.
        self.stats = {
            "frames_captured": 0,
            "fragments_emitted": 0,
            "avg_blur": 0.0,
            "track_quality": 1.0,
            "fps_actual": 0.0,
        }

    # ── Public API ────────────────────────────────────────────────────────────

    def start(self):
        """Start the capture thread."""
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Signal the capture thread to stop."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3.0)

    def get_latest_frame(self) -> Optional[np.ndarray]:
        """Return the most recent BGR frame (for MJPEG stream)."""
        return self._latest_bgr

    def reset_scene(self, scene_name: str):
        """Start a new scene — clears the frame buffer and resets pose tracker."""
        self.scene_name = scene_name
        self._frame_buffer.clear()
        self.tracker.reset()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _capture_loop(self):
        cap = cv2.VideoCapture(self.camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  settings.IMG_W)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, settings.IMG_H)
        cap.set(cv2.CAP_PROP_FPS,          self.target_fps)

        interval = 1.0 / self.target_fps
        blur_history = deque(maxlen=30)
        t_last = time.time()

        while self._running:
            t0 = time.time()
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.05)
                continue

            self._latest_bgr = frame.copy()

            # Quality gate.
            bscore = blur_score(frame)
            blur_history.append(bscore)
            if bscore < 80.0:
                time.sleep(max(0, interval - (time.time() - t0)))
                continue

            # Pose estimation.
            pose, quality = self.tracker.process(frame)

            cf = CapturedFrame(
                frame_id=self._frame_counter,
                timestamp=time.time(),
                image=frame,
                pose=pose,
                intrinsics=self.K.copy(),
                blur_score=bscore,
            )
            self._frame_buffer.append(cf)
            self._frame_counter += 1

            # Update stats.
            self.stats["frames_captured"]  = self._frame_counter
            self.stats["avg_blur"]         = float(np.mean(blur_history))
            self.stats["track_quality"]    = quality
            self.stats["fps_actual"]       = round(1.0 / max(time.time() - t_last, 1e-6), 1)
            t_last = time.time()

            # Emit fragment when buffer full.
            if len(self._frame_buffer) >= self.n_views:
                self._emit_fragment()
                # Slide window with overlap.
                for _ in range(self.n_views - self.overlap):
                    if self._frame_buffer:
                        self._frame_buffer.popleft()

            sleep_t = interval - (time.time() - t0)
            if sleep_t > 0:
                time.sleep(sleep_t)

        cap.release()

    def _emit_fragment(self):
        """Package buffered frames into a Fragment and call the callback."""
        frames = list(self._frame_buffer)[:self.n_views]

        # Estimate volume origin from median camera position.
        positions = np.stack([f.pose[:3, 3] for f in frames])
        vol_origin = positions.min(axis=0) - settings.VOXEL_SIZE * 4

        frag = Fragment(
            fragment_id=uuid.uuid4().hex[:10],
            scene_name=self.scene_name,
            frames=frames,
            vol_origin=vol_origin,
        )
        self._fragment_counter += 1
        self.stats["fragments_emitted"] = self._fragment_counter

        if self.on_fragment:
            self.on_fragment(frag)


# ─────────────────────────────────────────────────────────────────────────────
# Projection matrix builder  (used by NeuralRecon dataloader substitute)
# ─────────────────────────────────────────────────────────────────────────────

def build_proj_matrices(
    intrinsics: np.ndarray,   # (3, 3)
    extrinsics: np.ndarray,   # (4, 4)  world → camera
    n_scales:   int = 3,
) -> np.ndarray:
    """
    Build the (n_scales, 4, 4) projection matrices expected by NeuConNet.

    proj[s] = K_s @ [R | t]
    where K_s is the intrinsics scaled to feature map resolution at scale s.
    Scale 0 = full resolution, scale 1 = 1/2, scale 2 = 1/4.
    """
    proj_matrices = np.zeros((n_scales, 4, 4), dtype=np.float32)
    K = intrinsics.copy()

    for s in range(n_scales):
        K_s = K.copy()
        K_s[:2] /= (2 ** s)   # scale intrinsics for downsampled feature maps
        KR = K_s @ extrinsics[:3, :3]
        Kt = K_s @ extrinsics[:3,  3]
        proj_matrices[s, :3, :3] = KR
        proj_matrices[s, :3,  3] = Kt
        proj_matrices[s,  3,  3] = 1.0

    return proj_matrices
