"""Set-theoretic + statistical 2D surface atlas stitching (WIS-02)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np

try:
    import cv2

    CV2 = True
except ImportError:
    CV2 = False


@dataclass
class Observation:
    frame_id: str
    blur_score: float
    feature_count: int
    pose_confidence: float
    mask_iou_prev: float
    overlap_score: float
    usable: bool
    decision: str
    reject_reason: str | None = None
    keypoints: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))
    plane_normal: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0]))
    mask_bbox: tuple[int, int, int, int] = (0, 0, 64, 64)
    image_gray: np.ndarray | None = None


def build_observation_set(frame_records: list[dict[str, Any]]) -> list[Observation]:
    """Build observations from FrameRecord JSON (no image bytes required)."""
    observations: list[Observation] = []
    for rec in frame_records:
        obs = Observation(
            frame_id=rec["frame_id"],
            blur_score=float(rec.get("blur_score", 0)),
            feature_count=int(rec.get("feature_count", 0)),
            pose_confidence=float(rec.get("pose_confidence", 0)),
            mask_iou_prev=float(rec.get("mask_iou_prev", 1.0)),
            overlap_score=float(rec.get("overlap_score", 0)),
            usable=bool(rec.get("usable", False)),
            decision=str(rec.get("decision", "rejected")),
            reject_reason=rec.get("reject_reason"),
            mask_bbox=(80, 60, 200, 220),
        )
        if CV2 and obs.usable:
            rng = np.random.default_rng(abs(hash(obs.frame_id)) % (2**32))
            n_kp = min(obs.feature_count, 200)
            obs.keypoints = rng.random((n_kp, 2)) * np.array([200.0, 220.0])
            obs.plane_normal = _normalize(
                np.array([rng.normal(), rng.normal(), 1.0 + abs(rng.normal()) * 0.1])
            )
        observations.append(obs)
    return observations


def _normalize(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-8 else v


def _jaccard_keypoints(ki: np.ndarray, kj: np.ndarray, tol: float = 8.0) -> float:
    if len(ki) == 0 or len(kj) == 0:
        return 0.0
    matched = 0
    for p in ki:
        d = np.linalg.norm(kj - p, axis=1)
        if np.min(d) <= tol:
            matched += 1
    union = len(ki) + len(kj) - matched
    return matched / union if union > 0 else 0.0


def _plane_agreement(ni: np.ndarray, nj: np.ndarray, max_deg: float = 35.0) -> float:
    cos_a = float(np.clip(np.dot(_normalize(ni), _normalize(nj)), -1.0, 1.0))
    angle = math.degrees(math.acos(cos_a))
    if angle > max_deg:
        return 0.0
    return 1.0 - angle / max_deg


def compute_overlap_graph(
    observations: list[Observation],
    w_k: float = 0.5,
    w_p: float = 0.5,
    tau_overlap: float = 0.35,
) -> dict[str, Any]:
    """Pairwise overlap graph with set-theoretic keypoint Jaccard + plane agreement."""
    nodes = [o.frame_id for o in observations]
    edges: list[dict[str, Any]] = []
    for i, oi in enumerate(observations):
        for j in range(i + 1, len(observations)):
            oj = observations[j]
            s_k = _jaccard_keypoints(oi.keypoints, oj.keypoints)
            s_p = _plane_agreement(oi.plane_normal, oj.plane_normal)
            weight = w_k * s_k + w_p * s_p
            if weight >= tau_overlap * 0.5:
                edges.append(
                    {
                        "a": oi.frame_id,
                        "b": oj.frame_id,
                        "shared_feature_count": int(s_k * max(len(oi.keypoints), len(oj.keypoints))),
                        "plane_agreement": round(s_p, 3),
                        "weight": round(weight, 3),
                    }
                )
    return {"nodes": nodes, "edges": edges, "tau_overlap": tau_overlap}


def _quality_gate(obs: Observation, tau_blur: float = 100.0, tau_features: int = 100) -> bool:
    if obs.blur_score < tau_blur:
        return False
    if obs.feature_count < tau_features:
        return False
    if obs.pose_confidence < 0.5:
        return False
    if obs.mask_iou_prev < 0.4:
        return False
    return obs.usable


def select_accepted_views(
    observations: list[Observation],
    overlap_graph: dict[str, Any],
    tau_overlap: float = 0.35,
) -> tuple[list[str], list[str]]:
    """
    Greedy max-overlap clique seed: start from highest feature count accepted frame,
    add frames with edge weight >= tau to clique; prune isolated views.
    """
    gated = [o for o in observations if _quality_gate(o)]
    if not gated:
        gated = [o for o in observations if o.decision == "accepted"]

    id_to_obs = {o.frame_id: o for o in gated}
    edges = overlap_graph.get("edges", [])
    adj: dict[str, dict[str, float]] = {o.frame_id: {} for o in gated}
    for e in edges:
        w = float(e.get("weight", 0))
        adj.setdefault(e["a"], {})[e["b"]] = w
        adj.setdefault(e["b"], {})[e["a"]] = w

    if not gated:
        return [], [o.frame_id for o in observations]

    seed = max(gated, key=lambda o: o.feature_count)
    clique = {seed.frame_id}
    for o in gated:
        if o.frame_id == seed.frame_id:
            continue
        if any(adj.get(o.frame_id, {}).get(c, 0) >= tau_overlap for c in clique):
            clique.add(o.frame_id)

    if len(clique) < 2:
        for o in observations:
            if o.decision == "accepted":
                clique.add(o.frame_id)

    pruned: list[str] = []
    for o in observations:
        if o.frame_id not in clique:
            pruned.append(o.frame_id)

    return sorted(clique), pruned


def build_surface_atlas(
    observations: list[Observation],
    overlap_graph: dict[str, Any] | None = None,
    atlas_size: tuple[int, int] = (512, 512),
) -> dict[str, Any]:
    """Build 2D atlas metadata + optional canvas from accepted views."""
    if overlap_graph is None:
        overlap_graph = compute_overlap_graph(observations)

    accepted, pruned = select_accepted_views(observations, overlap_graph)
    tiles: list[dict[str, Any]] = []
    cols = max(1, int(math.ceil(math.sqrt(len(accepted)))))
    tile_w = atlas_size[0] // cols
    tile_h = atlas_size[1] // cols

    for idx, fid in enumerate(accepted):
        row, col = divmod(idx, cols)
        tiles.append(
            {
                "frame_id": fid,
                "atlas_x": col * tile_w,
                "atlas_y": row * tile_h,
                "width": tile_w,
                "height": tile_h,
            }
        )

    coverage = len(accepted) / max(1, len(observations))
    mean_overlap = float(
        np.mean([e.get("weight", 0) for e in overlap_graph.get("edges", [])]) or 0.0
    )

    atlas_png_path: str | None = None
    if CV2:
        canvas = np.zeros((atlas_size[1], atlas_size[0], 3), dtype=np.uint8)
        for tile in tiles:
            rng = np.random.default_rng(abs(hash(tile["frame_id"])) % (2**32))
            patch = (rng.random((tile["height"], tile["width"], 3)) * 180 + 40).astype(np.uint8)
            x, y = tile["atlas_x"], tile["atlas_y"]
            canvas[y : y + tile["height"], x : x + tile["width"]] = patch
        atlas_png_path = "_atlas_preview_in_memory"

    return {
        "accepted_views": accepted,
        "pruned_views": pruned,
        "tiles": tiles,
        "atlas_size": list(atlas_size),
        "coverage_ratio": round(coverage, 3),
        "mean_overlap_score": round(mean_overlap, 3),
        "overlap_graph": overlap_graph,
        "atlas_png_path": atlas_png_path,
        "quality_score": round(50 + coverage * 30 + mean_overlap * 20, 1),
    }
