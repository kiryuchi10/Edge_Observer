"""
backend/app/services/reconstruction_worker.py
─────────────────────────────────────────────────────────────────────────────
Runs NeuralRecon inference on each webcam Fragment.

Full data flow per fragment:
  Fragment (imgs + poses + K)
    ↓
  Preprocessing:
    • Resize to (H, W), normalise BGR→RGB, pixel-mean/std normalise
    • Build proj_matrices (N_views, N_scales, 4, 4)
    • Build world_to_aligned_camera (align z to scene floor)
  ↓
  MnasMulti 2D FPN backbone → pyramid features per view
    • Scale 0: (B, 24*α, H/4, W/4)
    • Scale 1: (B, 40*α, H/8, W/8)
    • Scale 2: (B, 80*α, H/16, W/16)
  ↓
  NeuConNet coarse-to-fine 3D:
    Layer 0 (coarsest, 8× voxel):
      back_project → volume → SPVCNN → GRU fusion → occ/tsdf predict
    Layer 1 (4× voxel):
      upsample occupied voxels → back_project → SPVCNN → GRU → predict
    Layer 2 (finest, 2× voxel):
      upsample → back_project → SPVCNN → GRU → predict → output TSDF
  ↓
  GRUFusion (direct_substitute=True):
    Accumulate TSDF into global sparse volume across all fragments
  ↓
  save_mesh():  sparse TSDF → dense grid → marching_cubes → .ply
"""

import asyncio
import json
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from loguru import logger

from app.core.config import settings
from app.services.webcam_service import Fragment, build_proj_matrices

# NeuralRecon originals — imported from the adjacent repo root.
import sys
sys.path.insert(0, str(settings.NEURALRECON_ROOT))

try:
    from models.neuralrecon import NeuralRecon
    from config import cfg
    from yacs.config import CfgNode as CN
    NEURALRECON_AVAILABLE = True
except ImportError:
    NEURALRECON_AVAILABLE = False
    logger.warning("NeuralRecon not importable — running in DEMO mode (mock outputs)")


# ─────────────────────────────────────────────────────────────────────────────
# Job model
# ─────────────────────────────────────────────────────────────────────────────

class ReconJob:
    """Tracks state of one reconstruction session."""

    def __init__(self, session_id: str, scene_name: str):
        self.session_id     = session_id
        self.scene_name     = scene_name
        self.status         = "idle"        # idle | running | completed | failed
        self.fragments_proc = 0
        self.mesh_path:  Optional[str] = None
        self.error:      Optional[str] = None
        self.created_at     = datetime.utcnow().isoformat()
        self.updated_at     = datetime.utcnow().isoformat()
        self.log_lines:  List[str] = []
        self.tsdf_stats: Dict[str, Any] = {}

    def log(self, msg: str):
        ts = datetime.utcnow().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self.log_lines.append(line)
        if len(self.log_lines) > settings.MAX_LOG_LINES:
            self.log_lines = self.log_lines[-settings.MAX_LOG_LINES:]
        logger.info(f"[{self.session_id}] {msg}")

    def to_dict(self) -> dict:
        return {
            "session_id":     self.session_id,
            "scene_name":     self.scene_name,
            "status":         self.status,
            "fragments_proc": self.fragments_proc,
            "mesh_path":      self.mesh_path,
            "error":          self.error,
            "created_at":     self.created_at,
            "updated_at":     self.updated_at,
            "tsdf_stats":     self.tsdf_stats,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Preprocessing helpers  (mirrors NeuralRecon ScanNetDataset transforms)
# ─────────────────────────────────────────────────────────────────────────────

# NeuralRecon was trained with BGR mean/std (legacy torchvision convention).
PIXEL_MEAN = np.array([103.53, 116.28, 123.675], dtype=np.float32)
PIXEL_STD  = np.array([1.0, 1.0, 1.0], dtype=np.float32)


def preprocess_images(
    frames: list,
    target_h: int = settings.IMG_H,
    target_w: int = settings.IMG_W,
) -> torch.Tensor:
    """
    Convert list of BGR np.ndarray frames to NeuralRecon-normalised tensor.

    Returns:
        imgs: (N_views, 3, H, W) float32 tensor, BGR channel order, mean-subtracted.
    """
    processed = []
    for f in frames:
        img = f.image if hasattr(f, 'image') else f
        # Resize to model input resolution.
        img = cv2.resize(img, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
        img = img.astype(np.float32)
        img = (img - PIXEL_MEAN) / PIXEL_STD        # (H, W, 3)
        img = img.transpose(2, 0, 1)                # (3, H, W) — keep BGR
        processed.append(img)
    return torch.from_numpy(np.stack(processed))    # (N, 3, H, W)


def rotate_view_to_align_xyplane(Tr_camera_to_world: np.ndarray) -> np.ndarray:
    """
    Compute a rotation aligning the camera's up direction with the world XY plane.
    Mirrors IntrinsicsPoseToProjection.rotate_view_to_align_xyplane from datasets/transforms.py.
    """
    try:
        import transforms3d
        z_c = (np.linalg.inv(Tr_camera_to_world) @ np.array([0, 0, 1, 0]))[:3]
        axis = np.cross(z_c, np.array([0, -1, 0]))
        norm = np.linalg.norm(axis)
        if norm < 1e-6:
            return np.eye(3, dtype=np.float32)
        axis /= norm
        theta = np.arccos(np.clip(-z_c[1] / (np.linalg.norm(z_c) + 1e-8), -1, 1))
        quat = transforms3d.quaternions.axangle2quat(axis, theta)
        return transforms3d.quaternions.quat2mat(quat).astype(np.float32)
    except ImportError:
        return np.eye(3, dtype=np.float32)


def build_inputs_dict(fragment: Fragment, device: torch.device) -> dict:
    """
    Convert a Fragment into the inputs dict expected by NeuralRecon.forward().

    Keys produced:
      imgs                    (1, N_views, 3, H, W)
      vol_origin              (1, 3)
      vol_origin_partial      (1, 3)
      world_to_aligned_camera (1, 4, 4)
      proj_matrices           (1, N_views, N_scales, 4, 4)
      scene                   [str]
      fragment                [str]
    """
    n_views = len(fragment.frames)
    n_scales = settings.N_LAYER

    imgs = preprocess_images(fragment.frames)   # (N_views, 3, H, W)
    imgs = imgs.unsqueeze(0)                     # (1, N_views, 3, H, W)

    # Intrinsics and extrinsics.
    intrinsics  = np.stack([f.intrinsics for f in fragment.frames])   # (N, 3, 3)
    extrinsics  = np.stack([f.pose for f in fragment.frames])         # (N, 4, 4)

    # Projection matrices (1, N_views, N_scales, 4, 4).
    proj_all = np.stack([
        build_proj_matrices(intrinsics[i], extrinsics[i], n_scales)
        for i in range(n_views)
    ])  # (N_views, N_scales, 4, 4)
    proj_all = proj_all[np.newaxis]             # (1, N_views, N_scales, 4, 4)

    # World-to-aligned-camera using the middle frame.
    mid_pose = extrinsics[n_views // 2]          # (4, 4) cam → world
    R_align  = rotate_view_to_align_xyplane(mid_pose)
    R4       = np.eye(4, dtype=np.float32)
    R4[:3, :3] = R_align
    world_to_aligned = (R4 @ np.linalg.inv(mid_pose)).astype(np.float32)

    vol_origin = fragment.vol_origin.astype(np.float32)

    return {
        "imgs":                    imgs.to(device),
        "vol_origin":              torch.from_numpy(vol_origin).unsqueeze(0).to(device),
        "vol_origin_partial":      torch.from_numpy(vol_origin).unsqueeze(0).to(device),
        "world_to_aligned_camera": torch.from_numpy(world_to_aligned).unsqueeze(0).to(device),
        "proj_matrices":           torch.from_numpy(proj_all).to(device),
        "scene":                   [fragment.scene_name],
        "fragment":                [fragment.fragment_id],
    }


# ─────────────────────────────────────────────────────────────────────────────
# TSDF → mesh  (mirrors utils.SaveScene.tsdf2mesh)
# ─────────────────────────────────────────────────────────────────────────────

def tsdf_to_mesh(tsdf_vol: np.ndarray, origin: np.ndarray, voxel_size: float) -> object:
    """
    Run marching cubes on a TSDF volume and return a trimesh.Trimesh.
    Direct port of SaveScene.tsdf2mesh from utils.py.
    """
    import trimesh
    from skimage import measure

    if (tsdf_vol == 1).all():
        return trimesh.Trimesh()   # empty — no surface found

    verts, faces, norms, _ = measure.marching_cubes(tsdf_vol, level=0)
    verts_metric = verts * voxel_size + origin
    return trimesh.Trimesh(vertices=verts_metric, faces=faces, vertex_normals=norms)


# ─────────────────────────────────────────────────────────────────────────────
# Mock outputs for demo mode (when NeuralRecon is not installed)
# ─────────────────────────────────────────────────────────────────────────────

def _mock_outputs(fragment: Fragment) -> tuple:
    """Return synthetic TSDF output for demo/test without GPU."""
    n = 500
    import random
    coords = torch.randint(0, 64, (n, 4)).long()
    coords[:, 0] = 0
    tsdf = (torch.rand(n, 1) * 2 - 1) * 0.5
    return {"coords": coords, "tsdf": tsdf}, {"total_loss": torch.tensor(0.0)}


# ─────────────────────────────────────────────────────────────────────────────
# Reconstruction Worker
# ─────────────────────────────────────────────────────────────────────────────

class ReconstructionWorker:
    """
    Loads NeuralRecon checkpoint and processes Fragment objects.

    Processing loop (per fragment):
      1. Build inputs dict from Fragment.
      2. Run model.forward(inputs, save_mesh=True) — returns outputs, loss_dict.
      3. Outputs['scene_tsdf'] + outputs['origin'] → marching cubes → .ply.
      4. Update ReconJob stats and emit log lines.

    The worker maintains a single NeuralRecon model instance across fragments
    so the GRUFusion hidden state persists correctly between fragments
    (exactly as in the original demo.py pipeline).
    """

    def __init__(
        self,
        job:            ReconJob,
        on_mesh_ready:  Callable[[str, str], None] = None,   # (session_id, mesh_path)
        on_log:         Callable[[str, str], None] = None,   # (session_id, line)
    ):
        self.job           = job
        self.on_mesh_ready = on_mesh_ready
        self.on_log        = on_log
        self.model         = None
        self.device        = torch.device("cuda" if (settings.USE_GPU and torch.cuda.is_available()) else "cpu")

    # ── Model loading ─────────────────────────────────────────────────────────

    def load_model(self):
        """Load NeuralRecon with pretrained weights."""
        if not NEURALRECON_AVAILABLE:
            self.job.log("NeuralRecon not found — running in DEMO mode")
            return

        self.job.log(f"Loading model from {settings.CHECKPOINT_PATH}")
        cfg_file = str(settings.NEURALRECON_ROOT / settings.NEURALRECON_CONFIG)

        cfg.defrost()
        cfg.merge_from_file(cfg_file)
        cfg.freeze()

        self.model = NeuralRecon(cfg).to(self.device)
        self.model.eval()

        ckpt_path = Path(settings.CHECKPOINT_PATH)
        if ckpt_path.exists():
            state = torch.load(str(ckpt_path), map_location=self.device)
            # Handle both raw state_dict and wrapped checkpoint formats.
            sd = state.get("model", state.get("state_dict", state))
            self.model.load_state_dict(sd, strict=False)
            self.job.log(f"Checkpoint loaded: {ckpt_path.name}")
        else:
            self.job.log(f"WARNING: checkpoint not found at {ckpt_path} — using random weights")

        self.job.log(f"Model on device: {self.device}")

    # ── Fragment processing ───────────────────────────────────────────────────

    @torch.no_grad()
    def process_fragment(self, fragment: Fragment) -> Optional[str]:
        """
        Run one fragment through NeuralRecon.

        Returns the mesh file path if a new mesh was saved, else None.
        """
        t0 = time.time()
        self.job.log(f"Fragment {fragment.fragment_id} — {len(fragment.frames)} frames")

        if self.model is None:
            # Demo mode.
            outputs, loss_dict = _mock_outputs(fragment)
        else:
            inputs = build_inputs_dict(fragment, self.device)
            try:
                outputs, loss_dict = self.model(inputs, save_mesh=True)
            except Exception as e:
                self.job.log(f"ERROR in model.forward: {e}")
                return None

        self.job.fragments_proc += 1
        elapsed = round(time.time() - t0, 2)
        self.job.log(f"  ↳ forward pass {elapsed}s | loss={float(loss_dict.get('total_loss', 0)):.4f}")

        # Check if a mesh was saved by GRUFusion.save_mesh().
        mesh_path = None
        if "scene_tsdf" in outputs and outputs["scene_tsdf"]:
            mesh_path = self._extract_and_save_mesh(outputs, fragment)

        # Update TSDF statistics.
        if "coords" in outputs:
            n_vox = outputs["coords"].shape[0]
            self.job.tsdf_stats = {
                "active_voxels": n_vox,
                "fragment":      fragment.fragment_id,
                "device":        str(self.device),
            }
            self.job.log(f"  ↳ active voxels: {n_vox:,}")

        return mesh_path

    def _extract_and_save_mesh(self, outputs: dict, fragment: Fragment) -> Optional[str]:
        """Convert TSDF volume in outputs to a .ply file and return the path."""
        try:
            for i, scene_name in enumerate(outputs.get("scene_name", [])):
                tsdf_vol = outputs["scene_tsdf"][i]
                origin   = outputs["origin"][i]

                if torch.is_tensor(tsdf_vol):
                    tsdf_vol = tsdf_vol.cpu().numpy()
                if torch.is_tensor(origin):
                    origin = origin.cpu().numpy()

                mesh = tsdf_to_mesh(tsdf_vol, origin, settings.VOXEL_SIZE)
                if len(mesh.faces) == 0:
                    self.job.log("  ↳ no surface found in TSDF — skipping mesh save")
                    return None

                fname = f"{fragment.scene_name}_{fragment.fragment_id}.ply"
                save_path = Path(settings.MESH_DIR) / fname
                mesh.export(str(save_path))

                n_faces = len(mesh.faces)
                self.job.log(f"  ↳ mesh saved: {fname} ({n_faces:,} faces)")
                self.job.mesh_path = str(save_path)
                self.job.tsdf_stats["face_count"] = n_faces
                self.job.tsdf_stats["watertight"] = bool(mesh.is_watertight)

                if self.on_mesh_ready:
                    self.on_mesh_ready(self.job.session_id, str(save_path))

                return str(save_path)
        except Exception as e:
            self.job.log(f"  ↳ mesh extraction error: {e}")
        return None
