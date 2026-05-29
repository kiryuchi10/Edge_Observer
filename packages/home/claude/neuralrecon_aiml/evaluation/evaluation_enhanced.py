"""
evaluation_enhanced.py
─────────────────────────────────────────────────────────────────────────────
Comprehensive evaluation suite for the NeuralRecon pipeline.

Extends tools/evaluation.py with:
  1. TSDF-based metrics  (Acc, Comp, Chamfer, F-score) — same as original
  2. Mesh quality metrics (watertight, manifold, hole area, self-intersect)
  3. Confidence calibration — how well pred confidence predicts surface quality
  4. Per-scene leaderboard table with Pandas
  5. Super-resolution quality tracking (PSNR/SSIM per scene)
  6. JSON + CSV export for dashboard consumption

Run:
    python evaluation_enhanced.py \\
        --cfg config/test.yaml \\
        --results_dir results/scene_scannet_debug \\
        --output_dir evaluation_output/
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import torch
import trimesh
from loguru import logger
from skimage import measure

# ── Original NeuralRecon evaluation utilities (unchanged) ────────────────────
from tools.evaluation_utils import eval_mesh, eval_tsdf

# Optional pandas for rich tables.
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


# ─────────────────────────────────────────────────────────────────────────────
# 1.  TSDF + Mesh accuracy metrics (wraps original eval_mesh)
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_reconstruction(
    pred_mesh_path: str,
    gt_tsdf_path:   str,
    voxel_size:     float = 0.04,
    threshold:      float = 0.05,
) -> Dict[str, float]:
    """
    Run the standard NeuralRecon evaluation suite on one scene.

    Args:
        pred_mesh_path: Path to predicted .ply mesh.
        gt_tsdf_path:   Path to ground truth .npz (contains 'tsdf' and 'origin').
        voxel_size:     Voxel size in metres.
        threshold:      Distance threshold for F-score (in metres).

    Returns:
        Dict with keys: acc, comp, chamfer, precision, recall, fscore.
    """
    gt_data = np.load(gt_tsdf_path, allow_pickle=True)
    gt_tsdf = gt_data['tsdf']
    origin  = gt_data['origin']

    # Reconstruct GT mesh from TSDF using marching cubes (same as SaveScene.tsdf2mesh).
    verts, faces, norms, _ = measure.marching_cubes(gt_tsdf, level=0)
    verts_metric = verts * voxel_size + origin
    gt_mesh = trimesh.Trimesh(vertices=verts_metric, faces=faces, vertex_normals=norms)

    pred_mesh = trimesh.load(pred_mesh_path, force='mesh')
    metrics = eval_mesh(pred_mesh, gt_mesh, threshold=threshold)
    return {k: float(round(v, 5)) for k, v in metrics.items()}


# ─────────────────────────────────────────────────────────────────────────────
# 2.  Mesh quality analysis
# ─────────────────────────────────────────────────────────────────────────────

def mesh_quality_report(mesh_path: str) -> Dict[str, object]:
    """
    Detailed mesh quality report using trimesh.

    Checks:
      • Watertight (no boundary edges)
      • Manifold (every edge shared by exactly 2 faces)
      • Self-intersection count
      • Hole area (total area of non-manifold boundary loops)
      • Face count, vertex count, surface area, volume
      • Aspect ratio statistics (mean/max of triangle aspect ratios)

    Returns:
        Dict of quality metrics suitable for dashboard display.
    """
    mesh = trimesh.load(mesh_path, force='mesh')
    n_verts = len(mesh.vertices)
    n_faces = len(mesh.faces)

    # Basic checks.
    watertight = bool(mesh.is_watertight)
    manifold   = bool(mesh.is_volume)   # trimesh considers volume = watertight + oriented

    # Self-intersection detection (expensive — skip on large meshes).
    if n_faces < 500_000:
        try:
            collisions = trimesh.collision.manager_other(mesh, mesh)
            n_self_intersect = len(collisions) if collisions else 0
        except Exception:
            n_self_intersect = -1   # -1 = could not compute
    else:
        n_self_intersect = -1

    # Hole area: sum of boundary edge loop areas (0 if watertight).
    hole_area = 0.0
    if not watertight:
        try:
            outline = mesh.outline()   # returns paths along boundary edges
            hole_area = float(outline.area) if hasattr(outline, 'area') else 0.0
        except Exception:
            hole_area = -1.0

    # Triangle aspect ratios: circumradius / (2 × inradius) — 1 = equilateral.
    edges = mesh.vertices[mesh.faces[:, 1:]] - mesh.vertices[mesh.faces[:, :2]]
    a = np.linalg.norm(edges[:, 0], axis=-1)
    b = np.linalg.norm(edges[:, 1], axis=-1)
    c = np.linalg.norm(mesh.vertices[mesh.faces[:, 0]] - mesh.vertices[mesh.faces[:, 2]], axis=-1)
    s = (a + b + c) / 2.0
    area_tri = np.sqrt(np.maximum(s * (s-a) * (s-b) * (s-c), 1e-16))
    aspect = (a * b * c) / (8.0 * area_tri + 1e-16)

    return {
        'face_count':        n_faces,
        'vertex_count':      n_verts,
        'surface_area_m2':   round(float(mesh.area),   4),
        'volume_m3':         round(float(mesh.volume) if watertight else 0.0, 4),
        'watertight':        watertight,
        'manifold':          manifold,
        'self_intersections': n_self_intersect,
        'hole_area_m2':      round(hole_area, 5),
        'aspect_ratio_mean': round(float(aspect.mean()), 4),
        'aspect_ratio_max':  round(float(aspect.max()),  4),
        'aspect_ratio_p95':  round(float(np.percentile(aspect, 95)), 4),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3.  Confidence calibration
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_confidence_calibration(
    pred_conf: torch.Tensor,    # (N,)  predicted confidence ∈ [0, 1]
    surface_dist: torch.Tensor, # (N,)  distance of each predicted voxel to GT surface
    threshold: float = 0.04,    # voxel_size — within this → "correct"
) -> Dict[str, float]:
    """
    Measure how well the model's predicted confidence correlates with
    geometric accuracy.

    Bins voxels by predicted confidence, computes fraction of "correct"
    predictions (within threshold of GT surface) in each bin.
    A well-calibrated model has high-confidence bins with high accuracy.

    Returns:
        Dict with ECE (expected calibration error) and per-bin accuracy.
    """
    n_bins = 10
    bin_edges = np.linspace(0, 1, n_bins + 1)
    conf_np = pred_conf.float().cpu().numpy()
    dist_np = surface_dist.float().cpu().numpy()
    correct = dist_np < threshold

    bin_acc   = []
    bin_conf  = []
    bin_count = []

    for lo, hi in zip(bin_edges[:-1], bin_edges[1:]):
        mask = (conf_np >= lo) & (conf_np < hi)
        if mask.sum() == 0:
            continue
        acc  = correct[mask].mean()
        conf = conf_np[mask].mean()
        bin_acc.append(float(acc))
        bin_conf.append(float(conf))
        bin_count.append(int(mask.sum()))

    # ECE = Σ (|bin_count| / N) * |acc - conf|
    total = sum(bin_count) + 1e-9
    ece = sum(cnt / total * abs(acc - conf) for acc, conf, cnt in zip(bin_acc, bin_conf, bin_count))

    return {
        'ece':       round(float(ece), 5),
        'bin_acc':   bin_acc,
        'bin_conf':  bin_conf,
        'bin_count': bin_count,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Super-resolution quality tracking
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_superres_batch(
    orig_paths: List[str],
    sr_paths:   List[str],
) -> Dict[str, float]:
    """
    Compute mean PSNR and SSIM across a batch of SR results.
    Matches original images (resized to SR size) for fair comparison.

    Returns:
        Dict: {mean_psnr, mean_ssim, min_psnr, max_psnr, std_psnr}
    """
    import cv2
    from skimage.metrics import (
        peak_signal_noise_ratio as psnr_fn,
        structural_similarity as ssim_fn,
    )

    psnrs, ssims = [], []
    for orig_p, sr_p in zip(orig_paths, sr_paths):
        orig = cv2.imread(orig_p)
        sr   = cv2.imread(sr_p)
        if orig is None or sr is None:
            continue
        h, w = sr.shape[:2]
        orig_r = cv2.resize(orig, (w, h), interpolation=cv2.INTER_LANCZOS4)
        psnrs.append(float(psnr_fn(orig_r, sr, data_range=255)))
        ssims.append(float(ssim_fn(orig_r, sr, channel_axis=2, data_range=255)))

    psnrs_np = np.array(psnrs) if psnrs else np.array([0.0])
    return {
        'mean_psnr': round(float(psnrs_np.mean()), 3),
        'min_psnr':  round(float(psnrs_np.min()),  3),
        'max_psnr':  round(float(psnrs_np.max()),  3),
        'std_psnr':  round(float(psnrs_np.std()),  3),
        'mean_ssim': round(float(np.mean(ssims)) if ssims else 0.0, 4),
        'n_images':  len(psnrs),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5.  Scene-level leaderboard
# ─────────────────────────────────────────────────────────────────────────────

def build_leaderboard(
    scene_metrics: Dict[str, Dict],
    output_dir: str,
) -> Optional[object]:
    """
    Aggregate per-scene metrics into a leaderboard table and export as CSV/JSON.

    Args:
        scene_metrics: { scene_name → {acc, comp, chamfer, fscore, ...} }
        output_dir:    Directory to write leaderboard.csv and leaderboard.json.

    Returns:
        pandas DataFrame if available, else None.
    """
    rows = []
    for scene, m in scene_metrics.items():
        row = {'scene': scene}
        row.update(m)
        rows.append(row)

    # Sort by F-score descending.
    rows.sort(key=lambda r: r.get('fscore', 0), reverse=True)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    with open(out / 'leaderboard.json', 'w') as f:
        json.dump(rows, f, indent=2)
    logger.info(f"Leaderboard saved: {out / 'leaderboard.json'}")

    if HAS_PANDAS:
        df = pd.DataFrame(rows)
        df.to_csv(out / 'leaderboard.csv', index=False)
        logger.info(f"Leaderboard CSV:  {out / 'leaderboard.csv'}")
        return df
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 6.  Full evaluation pipeline
# ─────────────────────────────────────────────────────────────────────────────

def run_full_evaluation(
    results_dir: str,
    gt_dir:      str,
    output_dir:  str,
    voxel_size:  float = 0.04,
) -> Dict:
    """
    Scan `results_dir` for *.ply files, evaluate each against its matching
    GT TSDF in `gt_dir`, compute mesh quality, and produce leaderboard.

    Expected directory layout:
        results_dir/
            scene0001_00.ply
            scene0002_00.ply
            ...
        gt_dir/
            scene0001_00.npz
            scene0002_00.npz
            ...

    Returns:
        Full aggregated metrics dict.
    """
    scene_metrics = {}
    pred_plys = sorted(Path(results_dir).glob('*.ply'))

    for pred_path in pred_plys:
        scene = pred_path.stem
        gt_path = Path(gt_dir) / f'{scene}.npz'

        if not gt_path.exists():
            logger.warning(f"No GT found for {scene}, skipping.")
            continue

        logger.info(f"Evaluating {scene} ...")
        try:
            recon = evaluate_reconstruction(str(pred_path), str(gt_path), voxel_size)
            quality = mesh_quality_report(str(pred_path))
            scene_metrics[scene] = {**recon, **quality}
        except Exception as e:
            logger.error(f"Failed to evaluate {scene}: {e}")
            scene_metrics[scene] = {'error': str(e)}

    # Aggregate mean metrics.
    numeric_keys = [k for k in next(iter(scene_metrics.values()), {}).keys()
                    if isinstance(next(iter(scene_metrics.values()), {}).get(k), (int, float))]
    aggregated = {}
    for k in numeric_keys:
        vals = [v[k] for v in scene_metrics.values() if isinstance(v.get(k), (int, float))]
        if vals:
            aggregated[f'mean_{k}'] = round(float(np.mean(vals)), 5)

    all_metrics = {'scenes': scene_metrics, 'aggregated': aggregated}

    # Save.
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / 'full_metrics.json', 'w') as f:
        json.dump(all_metrics, f, indent=2)

    build_leaderboard(scene_metrics, output_dir)

    logger.info("Aggregated results:")
    for k, v in aggregated.items():
        logger.info(f"  {k}: {v}")

    return all_metrics


# ─────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--results_dir', required=True)
    parser.add_argument('--gt_dir',      required=True)
    parser.add_argument('--output_dir',  default='evaluation_output')
    parser.add_argument('--voxel_size',  type=float, default=0.04)
    args = parser.parse_args()

    run_full_evaluation(
        results_dir=args.results_dir,
        gt_dir=args.gt_dir,
        output_dir=args.output_dir,
        voxel_size=args.voxel_size,
    )
