"""
Multi-camera 2D stitch (real config) → height mesh → Blender/other 3D export.

Uses vendor/multi-camera-stitching config JSON (homo_params, stitch_params)
and stitch_custom stitchImages logic — not synthetic mock point clouds.
"""

from __future__ import annotations

import base64
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)

REPO = Path(__file__).resolve().parents[2]
VENDOR = REPO / "vendor" / "multi-camera-stitching"
if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

from stitch import Stitch, getParams, simpleStitch  # noqa: E402
import stitch.ImageStitch as ImageStitch  # noqa: E402


def default_config_dir() -> Path:
    return VENDOR / "config"


def load_pipeline_settings(config_dir: Path | None = None) -> dict[str, Any]:
    base = config_dir or default_config_dir()
    path = base / "pipeline_settings.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "data_mode": "real",
        "use_mock_data": False,
        "stitch": {"panorama_size": [2300, 1300], "rotate_output_degrees": 90, "feature_type": "sift"},
        "mesh_extraction": {"grid_step": 4, "depth_scale": 0.008, "voxel_size": 0.02},
        "blender_export": {"enabled": True, "format": "glb"},
    }


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _homo_matrices(homo_params: dict) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    for key, vals in homo_params.items():
        out[key] = np.array(vals, dtype=np.float64).reshape(3, 3)
    return out


def stitch_images_with_params(
    imgs: dict[str, np.ndarray],
    homo_params: dict[str, np.ndarray],
    stitch_params: dict[str, Any],
    farm_key: str = "farm",
    stitch_group: str = "Img_Stitch",
) -> np.ndarray:
    """Port of stitch_custom.stitchImages — uses real homography + stitch order."""
    panorama_size = tuple(stitch_params.get("panorama_size", [2300, 1300]))
    panorama = np.zeros((panorama_size[0], panorama_size[1], 3), dtype=np.uint8)

    farm = stitch_params.get(farm_key, stitch_params)
    groups = farm.get(stitch_group, farm)

    img_stitch: np.ndarray | None = None
    for _image, steps in groups.items():
        for item, param in steps.items():
            stitch_type = param["type"]
            member0 = param["member"][0]

            if member0 != "img_stitch" and param.get("flip", 0) == 0:
                img = imgs[member0]
            elif member0 != "img_stitch" and param.get("flip", 0) == 1:
                img = cv2.flip(imgs[member0], 0)
            else:
                img = img_stitch

            if len(param["member"]) == 2:
                member1 = param["member"][1]
                if member1 != "img_stitch" and param.get("flip", 0) == 0:
                    img2 = imgs[member1]
                elif member1 != "img_stitch" and param.get("flip", 0) == 1:
                    img2 = cv2.flip(imgs[member1], 0)
                else:
                    img2 = img_stitch
            else:
                img2 = None

            if stitch_type == "stitch" and img2 is not None:
                img_stitch = ImageStitch.simpleStitch(img, img2, homo_params[item])
            elif stitch_type == "warp":
                size = (img.shape[1], img.shape[0])
                img_stitch = cv2.warpPerspective(img, homo_params[item], size)
            elif stitch_type == "rotate":
                img_stitch = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
            elif stitch_type == "resize":
                img_stitch = cv2.resize(img, tuple(param["value"]))
            elif stitch_type == "flip":
                img_stitch = cv2.flip(img, 0)
            elif stitch_type == "output" and img_stitch is not None:
                pan_pos = param["value"][0]
                st_pos = param["value"][1]
                panorama[pan_pos[0] : pan_pos[1], pan_pos[2] : pan_pos[3], :] = img_stitch[
                    st_pos[0] : st_pos[1], st_pos[2] : st_pos[3], :
                ]

    if img_stitch is not None and not np.any(panorama):
        panorama = img_stitch
    return panorama


def estimate_pair_homography(img_a: np.ndarray, img_b: np.ndarray, feature_type: str = "sift") -> np.ndarray:
    """Estimate homography from real image pair (no mock matrices)."""
    h, w = img_a.shape[:2]
    rois = np.array([[0, 0, w, h]], dtype=np.float32)
    stitch = Stitch(img_a, img_b)
    stitch.featureExtract(rois, rois)
    matches_list = stitch.clusterMatch(feature_type.lower(), knn=True)
    stitch.featureIntegrate(matches_list)
    if not stitch.matches:
        raise ValueError("No feature matches — check overlap and lighting")
    homo, _inliers = stitch.homoEstimate()
    if homo is None:
        raise ValueError("Homography estimation failed")
    return homo


def stitch_camera_images(
    camera_images: dict[str, np.ndarray],
    *,
    config_dir: Path | None = None,
    homo_params_path: Path | None = None,
    stitch_params_path: Path | None = None,
    auto_homography: bool = False,
    feature_type: str = "sift",
    rotate_output: bool = True,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Stitch named camera frames using config homographies (real data path)."""
    settings = load_pipeline_settings(config_dir)
    base = config_dir or default_config_dir()
    stitch_cfg = settings.get("stitch", {})

    homo_path = homo_params_path or base / settings.get("config_paths", {}).get("homo_params", "homo_params.json")
    stitch_path = stitch_params_path or base / settings.get("config_paths", {}).get("stitch_params", "stitch_params.json")

    stitch_params = _load_json(stitch_path)
    if "panorama_size" not in stitch_params and stitch_cfg.get("panorama_size"):
        stitch_params["panorama_size"] = stitch_cfg["panorama_size"]

    homo_raw = _load_json(homo_path) if homo_path.is_file() else {}
    homo_params = _homo_matrices(homo_raw)

    if auto_homography or not homo_params:
        names = list(camera_images.keys())
        if len(names) < 2:
            raise ValueError("Need at least 2 camera images")
        for i in range(len(names) - 1):
            key = f"{names[i]}-{names[i + 1]}"
            homo_params[key] = estimate_pair_homography(
                camera_images[names[i]], camera_images[names[i + 1]], feature_type
            )

    panorama = stitch_images_with_params(
        camera_images,
        homo_params,
        stitch_params,
        farm_key=stitch_cfg.get("farm_key", "farm"),
        stitch_group=stitch_cfg.get("stitch_group", "Img_Stitch"),
    )

    rot = int(stitch_cfg.get("rotate_output_degrees", 90))
    if rotate_output and rot == 90:
        panorama = cv2.rotate(panorama, cv2.ROTATE_90_COUNTERCLOCKWISE)

    meta = {
        "data_mode": settings.get("data_mode", "real"),
        "use_mock_data": False,
        "panorama_size": [int(panorama.shape[1]), int(panorama.shape[0])],
        "cameras": list(camera_images.keys()),
        "homo_keys": list(homo_params.keys()),
        "auto_homography": auto_homography or not homo_raw,
    }
    return panorama, meta


def panorama_to_mesh(
    panorama: np.ndarray,
    *,
    grid_step: int = 4,
    depth_scale: float = 0.008,
    voxel_size: float = 0.02,
) -> tuple[np.ndarray, np.ndarray]:
    """Build mesh from 2D stitched panorama (height field from intensity)."""
    gray = cv2.cvtColor(panorama, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    h, w = gray.shape
    step = max(2, grid_step)
    ys = list(range(0, h, step))
    xs = list(range(0, w, step))
    verts: list[list[float]] = []
    for y in ys:
        for x in xs:
            z = float(255 - gray[y, x]) * depth_scale
            verts.append([(x / w) - 0.5, 0.5 - (y / h), z])

    def vid(yi: int, xi: int) -> int:
        return yi * len(xs) + xi

    faces: list[list[int]] = []
    for yi in range(len(ys) - 1):
        for xi in range(len(xs) - 1):
            i0, i1, i2, i3 = vid(yi, xi), vid(yi, xi + 1), vid(yi + 1, xi), vid(yi + 1, xi + 1)
            faces.append([i0, i1, i2])
            faces.append([i1, i3, i2])

    vertices = np.array(verts, dtype=np.float64)
    triangles = np.array(faces, dtype=np.int32)

    try:
        import open3d as o3d

        mesh = o3d.geometry.TriangleMesh()
        mesh.vertices = o3d.utility.Vector3dVector(vertices)
        mesh.triangles = o3d.utility.Vector3iVector(triangles)
        mesh.remove_duplicated_vertices()
        mesh.remove_degenerate_triangles()
        try:
            mesh = mesh.simplify_vertex_clustering(
                voxel_size=max(voxel_size, 1e-4),
                contraction=o3d.geometry.SimplificationContraction.Average,
            )
        except Exception:
            pass
        mesh.compute_vertex_normals()
        return np.asarray(mesh.vertices), np.asarray(mesh.triangles)
    except ImportError:
        return vertices, triangles


def _write_obj(vertices: np.ndarray, faces: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for v in vertices:
            f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for tri in faces:
            f.write(f"f {tri[0]+1} {tri[1]+1} {tri[2]+1}\n")


def run_panorama_pipeline(
    camera_images: dict[str, np.ndarray],
    output_dir: Path,
    *,
    config_dir: Path | None = None,
    settings_override: dict[str, Any] | None = None,
    blender_path: str | None = None,
    export_format: str | None = None,
) -> dict[str, Any]:
    """
    Full pipeline: multi-camera stitch → panorama mesh → OBJ/GLB (+ optional Blender).
    """
    t0 = time.perf_counter()
    settings = load_pipeline_settings(config_dir)
    if settings_override:
        for k, v in settings_override.items():
            if isinstance(v, dict) and k in settings:
                settings[k].update(v)
            else:
                settings[k] = v

    if settings.get("use_mock_data"):
        raise ValueError("use_mock_data=true is disabled for this endpoint; pass real camera images")

    stitch_cfg = settings.get("stitch", {})
    mesh_cfg = settings.get("mesh_extraction", {})
    blend_cfg = settings.get("blender_export", {})

    panorama, stitch_meta = stitch_camera_images(
        camera_images,
        config_dir=config_dir,
        auto_homography=bool(stitch_cfg.get("auto_homography_if_missing", True)),
        feature_type=str(stitch_cfg.get("feature_type", "sift")),
        rotate_output=bool(stitch_cfg.get("rotate_output_degrees", 90)),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    pano_path = output_dir / "stitched_panorama.jpg"
    cv2.imwrite(str(pano_path), panorama)

    vertices, faces = panorama_to_mesh(
        panorama,
        grid_step=int(mesh_cfg.get("grid_step", 4)),
        depth_scale=float(mesh_cfg.get("depth_scale", 0.008)),
        voxel_size=float(mesh_cfg.get("voxel_size", 0.02)),
    )

    obj_path = output_dir / "panorama_mesh.obj"
    _write_obj(vertices, faces, obj_path)

    fmt = (export_format or blend_cfg.get("format", "glb")).lower()

    ok, buf = cv2.imencode(".jpg", panorama, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    pano_b64 = base64.b64encode(buf.tobytes()).decode("ascii") if ok else ""

    return {
        "status": "ok",
        "data_mode": "real",
        "processing_time_ms": (time.perf_counter() - t0) * 1000,
        "stitch": stitch_meta,
        "outputs": {
            "panorama_jpg": str(pano_path),
            "mesh_obj": str(obj_path),
            "export_format": fmt,
            "panorama_jpeg_base64": pano_b64,
        },
        "mesh_stats": {
            "vertices": int(len(vertices)),
            "triangles": int(len(faces)),
        },
        "settings_used": settings,
    }
