"""Camera pose estimation backends for edge reconstruction."""

from __future__ import annotations

from typing import Optional

import cv2
import numpy as np


class EssentialMatrixPoseEstimator:
    """Relative pose via Essential Matrix — no external SLAM deps."""

    def __init__(self, camera_matrix: np.ndarray) -> None:
        self.K = camera_matrix
        self._prev_gray: Optional[np.ndarray] = None
        self._cumulative_pose = np.eye(4, dtype=np.float64)
        self._prev_pose = self._cumulative_pose.copy()

    def estimate(self, frame: np.ndarray) -> Optional[np.ndarray]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self._prev_gray is None:
            self._prev_gray = gray
            return self._cumulative_pose.copy()

        orb = cv2.ORB_create(2000)
        kp1, des1 = orb.detectAndCompute(self._prev_gray, None)
        kp2, des2 = orb.detectAndCompute(gray, None)
        if des1 is None or des2 is None:
            return None

        matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = matcher.match(des1, des2)
        if len(matches) < 8:
            return None

        pts1 = np.float32([kp1[m.queryIdx].pt for m in matches])
        pts2 = np.float32([kp2[m.trainIdx].pt for m in matches])
        E, mask = cv2.findEssentialMat(pts1, pts2, self.K, cv2.RANSAC, 0.999, 1.0)
        if E is None:
            return None

        _, R, t, _ = cv2.recoverPose(E, pts1, pts2, self.K, mask=mask)
        delta = np.eye(4, dtype=np.float64)
        delta[:3, :3] = R
        delta[:3, 3] = t.flatten()
        self._cumulative_pose = self._cumulative_pose @ delta
        self._prev_gray = gray
        return self._cumulative_pose.copy()

    def should_select(self, pose: np.ndarray, t_thresh: float = 0.10, r_thresh: float = 15.0) -> bool:
        delta = np.linalg.inv(self._prev_pose) @ pose
        t = float(np.linalg.norm(delta[:3, 3]))
        r = float(np.degrees(np.arccos(np.clip((np.trace(delta[:3, :3]) - 1) / 2, -1, 1))))
        if t > t_thresh or r > r_thresh:
            self._prev_pose = pose.copy()
            return True
        return False
