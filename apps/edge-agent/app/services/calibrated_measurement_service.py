"""Calibration-aware measurements from bbox / detection outputs."""

from __future__ import annotations

from typing import Any, Protocol


class _HasBbox(Protocol):
    bbox: tuple[int, int, int, int]


class CalibratedMeasurementService:
    """Uses intrinsics + pixels/mm for planar size readout from 2D boxes."""

    def __init__(self, calibration_data: dict[str, Any]) -> None:
        self.camera_matrix = calibration_data["camera_matrix"]
        self.dist_coeffs = calibration_data["dist_coeffs"]
        self.pixels_per_mm = float(calibration_data["pixels_per_mm"])

    def undistort_image(self, image: Any) -> Any:
        import cv2

        return cv2.undistort(image, self.camera_matrix, self.dist_coeffs)

    def measure_from_yolo_detection(self, image: Any, detection: _HasBbox) -> dict[str, float]:
        image_undist = self.undistort_image(image)
        x1, y1, x2, y2 = detection.bbox
        width_px = float(x2 - x1)
        height_px = float(y2 - y1)

        ppm = self.pixels_per_mm
        diag = ((width_px / ppm) ** 2 + (height_px / ppm) ** 2) ** 0.5
        return {
            "width_mm": width_px / ppm,
            "height_mm": height_px / ppm,
            "width_px": width_px,
            "height_px": height_px,
            "diag_mm": diag,
        }
