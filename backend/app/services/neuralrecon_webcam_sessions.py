"""NeuralRecon webcam→3D session state (stub + optional OpenCV capture)."""

from __future__ import annotations

import asyncio
import base64
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[3]
MESH_DIR = REPO / "backend" / "data" / "neuralrecon_webcam" / "meshes"
MESH_DIR.mkdir(parents=True, exist_ok=True)

_sessions: dict[str, "ReconSession"] = {}
_capture: "StubCapture | None" = None


@dataclass
class ReconSession:
    session_id: str
    scene_name: str
    status: str = "idle"
    fragments_proc: int = 0
    mesh_path: str | None = None
    error: str | None = None
    log_lines: list[str] = field(default_factory=list)
    tsdf_stats: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: _iso(time.time()))
    updated_at: str = field(default_factory=lambda: _iso(time.time()))
    _task: asyncio.Task | None = field(default=None, repr=False)

    def log(self, line: str) -> None:
        self.log_lines.append(f"[{_iso(time.time())}] {line}")
        self.updated_at = _iso(time.time())

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "scene_name": self.scene_name,
            "status": self.status,
            "fragments_proc": self.fragments_proc,
            "mesh_path": self.mesh_path,
            "error": self.error,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "tsdf_stats": self.tsdf_stats,
            "log_line_count": len(self.log_lines),
        }


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


class StubCapture:
    """Synthetic webcam frames when no USB camera is available."""

    def __init__(self) -> None:
        self._latest: np.ndarray | None = None
        self.stats = {
            "frames_captured": 0,
            "fragments_emitted": 0,
            "fps_actual": 10.0,
            "track_quality": 0.92,
            "avg_blur": 280.0,
        }

    def tick(self) -> None:
        t = time.time()
        h, w = 240, 320
        y, x = np.ogrid[:h, :w]
        img = np.zeros((h, w, 3), dtype=np.uint8)
        img[..., 0] = (128 + 80 * np.sin(t + x / 40)).astype(np.uint8)
        img[..., 1] = (100 + 60 * np.cos(t + y / 30)).astype(np.uint8)
        img[..., 2] = (90 + 50 * np.sin(t * 0.7)).astype(np.uint8)
        self._latest = img
        self.stats["frames_captured"] += 1

    def get_latest_frame(self) -> np.ndarray | None:
        return self._latest

    def get_latest_jpeg_b64(self) -> str | None:
        frame = self._latest
        if frame is None:
            return None
        try:
            import cv2

            _, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            return base64.b64encode(buf.tobytes()).decode()
        except Exception:
            return None


def get_capture() -> StubCapture:
    global _capture
    if _capture is None:
        _capture = StubCapture()
    return _capture


def list_sessions() -> list[dict[str, Any]]:
    return [s.to_dict() for s in _sessions.values()]


def get_session(session_id: str) -> ReconSession | None:
    return _sessions.get(session_id)


async def start_session(
    scene_name: str,
    camera_index: int = 0,
    n_views: int = 9,
    target_fps: float = 10.0,
) -> ReconSession:
    sid = uuid.uuid4().hex[:10]
    job = ReconSession(session_id=sid, scene_name=scene_name)
    job.status = "running"
    job.log(f"Session started (camera_index={camera_index}, n_views={n_views}, fps={target_fps})")
    job.log("NeuralRecon stub mode — reference: packages/neuralrecon_aiml + vision_3d_pipeline")
    _sessions[sid] = job
    job._task = asyncio.create_task(_run_stub_loop(job, n_views, target_fps))
    return job


async def _run_stub_loop(job: ReconSession, n_views: int, target_fps: float) -> None:
    cap = get_capture()
    interval = max(0.2, 1.0 / max(target_fps, 1.0))
    try:
        while job.status == "running":
            cap.tick()
            job.fragments_proc += 1
            fid = uuid.uuid4().hex[:6]
            loss = 0.06 + (job.fragments_proc % 10) * 0.003
            vox = 12_000 + job.fragments_proc * 8_200
            job.log(f"Fragment {fid} — {n_views} frames")
            job.log(f"  ↳ forward pass {0.17 + (job.fragments_proc % 5) * 0.02:.2f}s | loss={loss:.4f}")
            job.log(f"  ↳ active voxels: {vox:,}")
            job.tsdf_stats = {
                "active_voxels": vox,
                "fragments": job.fragments_proc,
                "track_quality": cap.stats.get("track_quality", 0.9),
            }
            if job.fragments_proc % 5 == 0:
                mesh = MESH_DIR / f"{job.scene_name}_{job.session_id}_f{job.fragments_proc}.ply"
                mesh.write_text(
                    "# NeuralRecon stub mesh\nv 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 2 3\nf 1 3 4\nf 1 4 2\n",
                    encoding="utf-8",
                )
                job.mesh_path = str(mesh)
                job.log(f"  ↳ mesh checkpoint: {mesh.name}")
            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        pass
    except Exception as exc:
        job.status = "failed"
        job.error = str(exc)
        job.log(f"ERROR: {exc}")


def stop_session(session_id: str) -> ReconSession | None:
    job = _sessions.get(session_id)
    if not job:
        return None
    job.status = "completed"
    job.log("Session stopped by user.")
    if job._task and not job._task.done():
        job._task.cancel()
    if not job.mesh_path:
        mesh = MESH_DIR / f"{job.scene_name}_{session_id}_final.ply"
        mesh.write_text("# final stub mesh\nv 0 0 0\nv 0.5 0 0\nv 0 0.5 0\nf 1 2 3\n", encoding="utf-8")
        job.mesh_path = str(mesh)
    return job


def list_meshes() -> list[dict[str, Any]]:
    out = []
    for p in sorted(MESH_DIR.glob("*.ply"), key=lambda x: x.stat().st_mtime, reverse=True):
        st = p.stat()
        out.append(
            {
                "filename": p.name,
                "url": f"/static/neuralrecon_meshes/{p.name}",
                "size_kb": round(st.st_size / 1024, 1),
                "mtime": st.st_mtime,
            }
        )
    return out


def pipeline_stages() -> list[dict[str, Any]]:
    return [
        {"id": 0, "name": "Webcam Capture", "layer": "edge", "tech": "OpenCV VideoCapture"},
        {"id": 1, "name": "Blur Filter", "layer": "edge", "tech": "Laplacian variance"},
        {"id": 2, "name": "Pose Estimation", "layer": "edge", "tech": "ORB + Essential Matrix"},
        {"id": 3, "name": "Fragment Buffer", "layer": "buffer", "tech": "N=9 frames, overlap=3"},
        {"id": 4, "name": "MnasMulti FPN", "layer": "model", "tech": "MobileNet-α FPN"},
        {"id": 5, "name": "Back-projection", "layer": "model", "tech": "grid_sample"},
        {"id": 6, "name": "SPVCNN 3D backbone", "layer": "model", "tech": "torchsparse (reference)"},
        {"id": 7, "name": "ConvGRU Fusion", "layer": "model", "tech": "Incremental GRU"},
        {"id": 8, "name": "TSDF Volume", "layer": "output", "tech": "Sparse TSDF fusion"},
        {"id": 9, "name": "Marching Cubes", "layer": "output", "tech": "skimage → .ply"},
    ]
