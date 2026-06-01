"""WebSocket /ws/stream-edge — server-side webcam pipeline for Raspberry Pi 5."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Optional, Set

import cv2
import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..pipeline.detector import ObjectDetector
from ..pipeline.detector_ncnn import NCNNDetector
from ..pipeline.exporter import MeshExporter
from ..pipeline.log_buffer import pipeline_log
from ..pipeline.reconstructor import Keyframe
from ..pipeline.reconstructor_open3d import MonocularDepthEstimator, Open3DTSDFReconstructor, RGBDFrame
from ..pipeline.segmentor import SiamMaskTracker
from ..pipeline.slam import EssentialMatrixPoseEstimator
from ..pipeline.stream_codec import CompressionProfile, FrameEncoder
from ..recon_config import recon_settings

logger = logging.getLogger(__name__)
router = APIRouter()


class EdgePipelineState:
    def __init__(self) -> None:
        self.encoder = FrameEncoder()
        self.clients: Set[WebSocket] = set()
        self.tracker: SiamMaskTracker | None = None
        self.tracking_active = False
        self.tracking_id: str | None = None
        self.fragment_keyframes: list[Keyframe] = []
        self.fragment_count = 0
        self.kf_count = 0
        self.fps = 0.0
        self.det_ms = 0.0
        self.seg_ms = 0.0
        self._detector: ObjectDetector | NCNNDetector | None = None
        self._slam: EssentialMatrixPoseEstimator | None = None
        self._reconstructor: Open3DTSDFReconstructor | None = None

    @property
    def detector(self) -> ObjectDetector | NCNNDetector:
        if self._detector is None:
            if recon_settings.yolo_backend == "ncnn":
                self._detector = NCNNDetector()
            else:
                self._detector = ObjectDetector()
        return self._detector

    @property
    def slam(self) -> EssentialMatrixPoseEstimator:
        if self._slam is None:
            fx = fy = 0.8 * recon_settings.frame_width
            cx, cy = recon_settings.frame_width / 2, recon_settings.frame_height / 2
            K = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=np.float64)
            self._slam = EssentialMatrixPoseEstimator(K)
        return self._slam

    @property
    def reconstructor(self) -> Open3DTSDFReconstructor:
        if self._reconstructor is None:
            self._reconstructor = Open3DTSDFReconstructor(
                voxel_length=recon_settings.voxel_size_cm / 100.0,
                width=recon_settings.frame_width,
                height=recon_settings.frame_height,
                fx=0.8 * recon_settings.frame_width,
                fy=0.8 * recon_settings.frame_width,
                cx=recon_settings.frame_width / 2,
                cy=recon_settings.frame_height / 2,
            )
        return self._reconstructor

    def init_tracking(self, frame: np.ndarray, bbox: tuple, det_id: str) -> bool:
        if self.tracker is None:
            self.tracker = SiamMaskTracker()
        try:
            self.tracker.init(frame, bbox)
            self.tracking_active = True
            self.tracking_id = det_id
            pipeline_log(f"Edge tracking started on {det_id}")
            return True
        except Exception as exc:
            logger.warning("tracker init failed: %s", exc)
            return False

    def stop_tracking(self) -> None:
        if self.tracker:
            self.tracker.reset()
        self.tracking_active = False
        self.tracking_id = None

    async def broadcast(self, payload: dict) -> None:
        msg = json.dumps(payload)
        dead: Set[WebSocket] = set()
        for ws in self.clients:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.add(ws)
        self.clients -= dead


_state = EdgePipelineState()


@router.websocket("/ws/stream-edge")
async def stream_edge(ws: WebSocket) -> None:
    await ws.accept()
    _state.clients.add(ws)
    pipeline_log("WS /ws/stream-edge client connected")

    cap = cv2.VideoCapture(recon_settings.webcam_device)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, recon_settings.frame_width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, recon_settings.frame_height)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    frame_idx = 0
    t_fps = time.time()
    profile = CompressionProfile()
    loop = asyncio.get_running_loop()

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                await asyncio.sleep(0.01)
                continue

            frame_idx += 1
            t0 = time.perf_counter()
            dets = await _state.detector.detect_async(frame)
            _state.det_ms = (time.perf_counter() - t0) * 1000

            pose = await loop.run_in_executor(None, _state.slam.estimate, frame)
            mask_b64: Optional[str] = None
            mask_iou = 0.0

            if _state.tracking_active and _state.tracker is not None:
                t1 = time.perf_counter()
                raw_mask, score = await loop.run_in_executor(None, _state.tracker.track, frame)
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
                refined = cv2.morphologyEx(raw_mask, cv2.MORPH_OPEN, kernel, iterations=2)
                refined = cv2.morphologyEx(refined, cv2.MORPH_CLOSE, kernel, iterations=2)
                mask_b64 = _state.encoder.encode_mask(refined)
                mask_iou = score
                _state.seg_ms = (time.perf_counter() - t1) * 1000

                if pose is not None and _state.slam.should_select(pose):
                    _state.kf_count += 1
                    _state.fragment_keyframes.append(
                        Keyframe(image=frame, mask=refined, pose=pose, timestamp=time.time())
                    )
                    if len(_state.fragment_keyframes) >= recon_settings.fragment_size:
                        asyncio.create_task(_reconstruct_fragment(list(_state.fragment_keyframes)))
                        _state.fragment_keyframes = []
                        _state.fragment_count += 1

            now = time.time()
            _state.fps = 1.0 / max(now - t_fps, 1e-6)
            t_fps = now

            b64, skip = _state.encoder.encode(frame, profile)
            if skip:
                await asyncio.sleep(1 / recon_settings.target_fps)
                continue

            payload = {
                "type": "frame",
                "frame": b64,
                "detections": [
                    {
                        "id": getattr(d, "id", f"d{i}"),
                        "cls": d.cls,
                        "conf": round(getattr(d, "confidence", getattr(d, "conf", 0.0)), 3),
                        "bbox": list(d.bbox),
                        "selected": getattr(d, "id", None) == _state.tracking_id,
                    }
                    for i, d in enumerate(dets)
                ],
                "mask": mask_b64,
                "status": {
                    "fragment_frames": len(_state.fragment_keyframes),
                    "tracker_initialized": _state.tracking_active,
                },
                "metrics": {
                    "det_ms": round(_state.det_ms, 1),
                    "seg_ms": round(_state.seg_ms, 1),
                    "iou": round(mask_iou, 3),
                    "voxels": _state.kf_count * 1200,
                },
            }
            await ws.send_text(json.dumps(payload))

            if frame_idx % 30 == 0:
                profile = _state.encoder.bw.recommended_profile()
                await ws.send_text(
                    json.dumps(
                        {
                            "type": "metrics",
                            "fps": round(_state.fps, 1),
                            "detectionMs": round(_state.det_ms, 1),
                            "segmentMs": round(_state.seg_ms, 1),
                            "maskIou": round(mask_iou, 3),
                            "keyframeCount": _state.kf_count,
                            "fragmentCount": _state.fragment_count,
                            "bwMbps": round(_state.encoder.bw.bw_mbps, 2),
                        }
                    )
                )

            await asyncio.sleep(max(0, 1 / recon_settings.target_fps - _state.det_ms / 1000))
    except WebSocketDisconnect:
        logger.info("WS /ws/stream-edge disconnected")
    finally:
        _state.clients.discard(ws)
        cap.release()


async def _reconstruct_fragment(keyframes: list[Keyframe]) -> None:
    try:
        exporter = MeshExporter()
        t0 = time.perf_counter()
        depth_est = MonocularDepthEstimator(recon_settings.midas_model)
        recon = _state.reconstructor

        for kf in keyframes:
            depth = await asyncio.get_running_loop().run_in_executor(None, depth_est.estimate, kf.image)
            await recon.integrate_async(
                RGBDFrame(color=kf.image, depth=depth, pose=kf.pose, mask=kf.mask)
            )
        result = await recon.extract_mesh_async()
        recon.reset()
        if result is None:
            return

        glb_path, exported_id = exporter.export_glb(result.verts, result.faces, result.normals)
        recon_ms = (time.perf_counter() - t0) * 1000
        pipeline_log(f"Edge mesh {exported_id}: {len(result.verts)} verts ({recon_ms:.0f}ms)")

        await _state.broadcast(
            {
                "type": "mesh",
                "mesh_id": exported_id,
                "vertices": len(result.verts),
                "faces": len(result.faces),
                "download_url": f"/api/export/{exported_id}",
                "reconMs": round(recon_ms, 1),
            }
        )
    except Exception as exc:
        pipeline_log(f"Edge reconstruction failed: {exc}", level="ERROR")
        logger.exception("edge reconstruct: %s", exc)


@router.get("/api/pipeline/edge-status")
async def edge_status() -> dict:
    det = _state._detector
    return {
        "edge_mode": recon_settings.edge_mode,
        "yolo_backend": recon_settings.yolo_backend,
        "recon_backend": recon_settings.recon_backend,
        "tracking": _state.tracking_active,
        "keyframeCount": _state.kf_count,
        "fragmentCount": _state.fragment_count,
        "fps": round(_state.fps, 1),
        "bwMbps": round(_state.encoder.bw.bw_mbps, 2),
        "detector_mode": det.mode if det else "lazy",
    }
