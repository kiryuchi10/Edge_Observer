"""Face mesh landmark fitting, ROI detection, and stitch→3D view multiplot."""

from __future__ import annotations

import base64
import io
from typing import Any

import cv2
import numpy as np

# Template anchor indices (demo 20-point layout in faceMeshConfig)
TEMPLATE_ANCHORS = {
    "left_eye": np.array([0.43, 0.38], dtype=np.float64),
    "right_eye": np.array([0.57, 0.38], dtype=np.float64),
    "nose": np.array([0.50, 0.48], dtype=np.float64),
    "mouth": np.array([0.50, 0.74], dtype=np.float64),
}


def _similarity_transform(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """2D similarity transform (scale + rotation + translation) via least squares."""
    src = np.asarray(src, dtype=np.float64)
    dst = np.asarray(dst, dtype=np.float64)
    n = src.shape[0]
    src_c = src - src.mean(axis=0)
    dst_c = dst - dst.mean(axis=0)
    num = (dst_c * src_c).sum()
    den = (src_c**2).sum() + 1e-9
    scale = np.sqrt((dst_c**2).sum() / den) if den > 0 else 1.0
    angle = np.arctan2(
        (src_c[:, 0] * dst_c[:, 1] - src_c[:, 1] * dst_c[:, 0]).sum(),
        num,
    )
    c, s = np.cos(angle), np.sin(angle)
    r = scale * np.array([[c, -s], [s, c]])
    t = dst.mean(axis=0) - r @ src.mean(axis=0)
    m = np.eye(3)
    m[:2, :2] = r
    m[:2, 2] = t
    return m


def apply_transform_to_landmarks(
    landmarks: list[dict],
    matrix: np.ndarray,
) -> list[dict]:
    out = []
    for p in landmarks:
        v = np.array([p["x"], p["y"], 1.0])
        xy = matrix @ v
        out.append(
            {
                "id": p["id"],
                "x": float(np.clip(xy[0], 0.0, 1.0)),
                "y": float(np.clip(xy[1], 0.0, 1.0)),
            }
        )
    return out


def fit_landmarks_from_anchors(
    landmarks: list[dict],
    anchors: dict[str, dict[str, float]],
) -> dict[str, Any]:
    """Warp all landmarks so template eyes/nose/mouth align to user clicks."""
    src_pts = []
    dst_pts = []
    for name, tpl in TEMPLATE_ANCHORS.items():
        if name not in anchors:
            continue
        src_pts.append(tpl)
        dst_pts.append([anchors[name]["x"], anchors[name]["y"]])
    if len(src_pts) < 2:
        raise ValueError("Provide at least 2 anchor points (eyes, nose, mouth)")
    m = _similarity_transform(np.array(src_pts), np.array(dst_pts))
    fitted = apply_transform_to_landmarks(landmarks, m)
    return {"landmarks": fitted, "transform": m[:2, :].tolist()}


def detect_face_roi(
    image_b64: str | None = None,
    landmarks: list[dict] | None = None,
) -> dict[str, Any]:
    """Face bbox + coarse mask (Haar cascade or landmark hull)."""
    img = None
    if image_b64:
        raw = base64.b64decode(image_b64.split(",")[-1])
        arr = np.frombuffer(raw, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)

    h, w = (img.shape[0], img.shape[1]) if img is not None else (480, 640)
    bbox = None
    method = "landmark_hull"

    if img is not None:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = cascade.detectMultiScale(gray, 1.1, 5, minSize=(80, 80))
        if len(faces) > 0:
            x, y, bw, bh = max(faces, key=lambda f: f[2] * f[3])
            bbox = {
                "x": float(x / w),
                "y": float(y / h),
                "w": float(bw / w),
                "h": float(bh / h),
            }
            method = "haar_cascade"

    if bbox is None and landmarks:
        xs = [p["x"] for p in landmarks]
        ys = [p["y"] for p in landmarks]
        pad = 0.08
        x0, x1 = max(0, min(xs) - pad), min(1, max(xs) + pad)
        y0, y1 = max(0, min(ys) - pad), min(1, max(ys) + pad)
        bbox = {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}

    if bbox is None:
        bbox = {"x": 0.2, "y": 0.15, "w": 0.6, "h": 0.75}

    mask_b64 = None
    if img is not None:
        mask = np.zeros((h, w), dtype=np.uint8)
        x0 = int(bbox["x"] * w)
        y0 = int(bbox["y"] * h)
        x1 = int((bbox["x"] + bbox["w"]) * w)
        y1 = int((bbox["y"] + bbox["h"]) * h)
        if landmarks and len(landmarks) >= 3:
            pts = np.array([[int(p["x"] * w), int(p["y"] * h)] for p in landmarks], dtype=np.int32)
            cv2.fillConvexPoly(mask, cv2.convexHull(pts), 255)
            method = "convex_hull"
        else:
            cv2.rectangle(mask, (x0, y0), (x1, y1), 255, -1)
        _, enc = cv2.imencode(".png", mask)
        mask_b64 = base64.b64encode(enc.tobytes()).decode()

    return {"bbox": bbox, "mask_png_b64": mask_b64, "method": method, "image_size": {"w": w, "h": h}}


def _compose_grid_opencv(views: dict[str, np.ndarray], labels: list[tuple[str, str]]) -> str:
    """Fallback multiplot without matplotlib."""
    thumb_h, thumb_w = 120, 160
    tiles = []
    for key, _ in labels:
        im = views[key]
        tiles.append(cv2.resize(im, (thumb_w, thumb_h)))
    row1 = np.hstack(tiles[:4])
    row2 = np.hstack(tiles[4:7] + [np.zeros((thumb_h, thumb_w, 3), dtype=np.uint8)])
    grid = np.vstack([row1, row2])
    _, buf = cv2.imencode(".png", cv2.cvtColor(grid, cv2.COLOR_RGB2BGR))
    return base64.b64encode(buf.tobytes()).decode()


def stitch_views_multiplot(
    image_b64: str | None = None,
    title: str = "2D stitch → 3D views",
) -> dict[str, Any]:
    """Multiplot: stitched, top, facade, bottom, sides, depth stub."""
    if image_b64:
        raw = base64.b64decode(image_b64.split(",")[-1])
        arr = np.frombuffer(raw, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB) if bgr is not None else None
    else:
        rgb = None

    if rgb is None:
        h, w = 360, 480
        y, x = np.ogrid[:h, :w]
        rgb = np.zeros((h, w, 3), dtype=np.uint8)
        rgb[..., 0] = (120 + 80 * np.sin(x / 40)).astype(np.uint8)
        rgb[..., 1] = (100 + 60 * np.cos(y / 35)).astype(np.uint8)
        rgb[..., 2] = 90

    h, w = rgb.shape[:2]
    panels: dict[str, Any] = {}

    def crop_norm(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
        xa, xb = int(x0 * w), int(x1 * w)
        ya, yb = int(y0 * h), int(y1 * h)
        return rgb[ya:yb, xa:xb]

    views = {
        "stitched_full": rgb,
        "top": crop_norm(0.15, 0.0, 0.85, 0.35),
        "facade": crop_norm(0.2, 0.2, 0.8, 0.85),
        "bottom": crop_norm(0.15, 0.65, 0.85, 1.0),
        "left": crop_norm(0.0, 0.15, 0.35, 0.9),
        "right": crop_norm(0.65, 0.15, 1.0, 0.9),
    }
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    depth_stub = cv2.applyColorMap(
        cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8),
        cv2.COLORMAP_VIRIDIS,
    )
    views["depth_stub"] = cv2.cvtColor(depth_stub, cv2.COLOR_BGR2RGB)

    order = [
        ("stitched_full", "Stitched / input"),
        ("top", "Top"),
        ("facade", "Facade (front)"),
        ("bottom", "Bottom"),
        ("left", "Left"),
        ("right", "Right"),
        ("depth_stub", "Depth (stub)"),
    ]
    for key, label in order:
        _, buf = cv2.imencode(".jpg", cv2.cvtColor(views[key], cv2.COLOR_RGB2BGR))
        panels[key] = base64.b64encode(buf.tobytes()).decode()

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(2, 4, figsize=(14, 7))
        fig.suptitle(title, fontsize=12)
        for ax, (key, label) in zip(axes.flat, order):
            ax.imshow(views[key])
            ax.set_title(label, fontsize=9)
            ax.axis("off")
        axes.flat[-1].axis("off")
        buf = io.BytesIO()
        plt.tight_layout()
        fig.savefig(buf, format="png", dpi=120, facecolor="#0f172a")
        plt.close(fig)
        panels["multiplot_png_b64"] = base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        panels["multiplot_png_b64"] = _compose_grid_opencv(views, order)

    return {"panels": panels, "labels": [label for _, label in order]}
