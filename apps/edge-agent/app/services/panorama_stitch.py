"""Two-image panorama stitch using vendor/multi-camera-stitching (SIFT + homography)."""

from __future__ import annotations

import base64
import contextlib
import io
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

VENDOR = Path(__file__).resolve().parents[4] / "vendor" / "multi-camera-stitching"
if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

from stitch import Stitch, simpleStitch  # noqa: E402


def _decode_image(data: bytes) -> np.ndarray:
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Invalid image bytes")
    return img


def _full_roi(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    return np.array([[0, 0, w, h]], dtype=np.float32)


def stitch_pair(left: bytes, right: bytes) -> dict[str, Any]:
    """Stitch two BGR/JPEG frames into a panorama (left warped onto right)."""
    t0 = time.perf_counter()
    img1 = _decode_image(left)
    img2 = _decode_image(right)

    with contextlib.redirect_stdout(io.StringIO()):
        stitch = Stitch(img1, img2)
        rois1 = _full_roi(img1)
        rois2 = _full_roi(img2)
        stitch.featureExtract(rois1, rois2)
        matches_list = stitch.clusterMatch("sift", knn=True)
        stitch.featureIntegrate(matches_list)

        if not stitch.matches:
            raise ValueError("No feature matches between frames — overlap or lighting may be insufficient")

        homo_mat, inlier_matches = stitch.homoEstimate()
        if homo_mat is None:
            raise ValueError("Homography estimation failed")

        panorama = simpleStitch(img1, img2, homo_mat)
    ok, buf = cv2.imencode(".jpg", panorama, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    if not ok:
        raise ValueError("Failed to encode panorama JPEG")

    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return {
        "mode": "multi-camera-stitching",
        "inlier_matches": len(inlier_matches),
        "total_matches": len(stitch.matches),
        "panorama_size": [int(panorama.shape[1]), int(panorama.shape[0])],
        "processing_time_ms": (time.perf_counter() - t0) * 1000,
        "image_jpeg_base64": b64,
    }


def library_info() -> dict[str, Any]:
    samples = VENDOR / "samples"
    sample_files = sorted(p.name for p in samples.glob("*.jpg")) if samples.is_dir() else []
    return {
        "library": "Multi-Depth-Multi-Camera-Stitching",
        "vendor_path": str(VENDOR.relative_to(VENDOR.parents[1])),
        "method": "SIFT + RANSAC homography + simpleStitch",
        "sample_images": sample_files,
        "opencv_available": True,
    }
