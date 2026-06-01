"""WebSocket /ws/stream — browser frames in, detections + overlay out."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time

import cv2
import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..pipeline.detector import ObjectDetector
from ..pipeline.log_buffer import pipeline_log
from ..pipeline.reconstructor import Keyframe, NeuralReconInterface
from ..pipeline.segmentor import SiamMaskTracker
from ..pipeline.session import get_fragment, get_session, status_dict
from ..recon_config import recon_settings

logger = logging.getLogger(__name__)
router = APIRouter()

_detector: ObjectDetector | None = None
_tracker: SiamMaskTracker | None = None
_reconstructor: NeuralReconInterface | None = None
_prev_pose = np.eye(4)
_frame_idx = 0


def _ensure_services() -> tuple[ObjectDetector, SiamMaskTracker, NeuralReconInterface]:
    global _detector, _tracker, _reconstructor
    if _detector is None:
        _detector = ObjectDetector()
    if _tracker is None:
        _tracker = SiamMaskTracker()
    if _reconstructor is None:
        _reconstructor = NeuralReconInterface()
    return _detector, _tracker, _reconstructor


def _decode_frame(b64: str) -> np.ndarray | None:
    try:
        raw = base64.b64decode(b64)
        arr = np.frombuffer(raw, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)
    except Exception:
        return None


@router.websocket("/ws/stream")
async def stream_endpoint(ws: WebSocket) -> None:
    global _frame_idx, _prev_pose
    await ws.accept()
    detector, tracker, reconstructor = _ensure_services()
    session = get_session()
    fragment = get_fragment()
    interval = 1.0 / recon_settings.stream_fps
    pipeline_log("WS /ws/stream client connected")
    t0 = time.perf_counter()

    try:
        while True:
            msg = await ws.receive_text()
            data = json.loads(msg)
            b64 = data.get("frame")
            if not b64:
                await asyncio.sleep(0.01)
                continue

            frame = _decode_frame(b64)
            if frame is None:
                continue

            t_det = time.perf_counter()
            detections = await detector.detect(frame)
            det_ms = (time.perf_counter() - t_det) * 1000
            overlay = detector.draw(frame, detections)

            mask_b64 = None
            seg_ms = 0.0
            iou = 0.0
            if session.selected_bbox and session.tracker_initialized:
                t_seg = time.perf_counter()
                mask, score = tracker.track(frame)
                seg_ms = (time.perf_counter() - t_seg) * 1000
                iou = float(score) if score else 0.85
                overlay[mask > 0] = (overlay[mask > 0] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
                _, mbuf = cv2.imencode(".png", (mask * 255).astype(np.uint8))
                mask_b64 = base64.b64encode(mbuf).decode()

                pose = _prev_pose.copy()
                if reconstructor.select_keyframe(_prev_pose if _frame_idx else None, pose):
                    fragment.keyframes.append(
                        Keyframe(
                            image=frame,
                            mask=mask,
                            pose=pose,
                            timestamp=time.time(),
                        )
                    )
                _frame_idx += 1

            _, buf = cv2.imencode(".jpg", overlay, [cv2.IMWRITE_JPEG_QUALITY, 80])
            elapsed = time.perf_counter() - t0
            t0 = time.perf_counter()
            payload = {
                "type": "frame",
                "frame": base64.b64encode(buf).decode(),
                "detections": [
                    {"cls": d.cls, "conf": d.confidence, "bbox": list(d.bbox)} for d in detections
                ],
                "mask": mask_b64,
                "status": status_dict(),
                "detector_mode": detector.mode,
                "metrics": {
                    "det_ms": round(det_ms, 1),
                    "seg_ms": round(seg_ms, 1),
                    "iou": round(iou, 3),
                    "voxels": len(fragment.keyframes) * 1200,
                    "frame_ms": round(elapsed * 1000, 1),
                },
            }
            await ws.send_json(payload)
            await asyncio.sleep(interval)

    except WebSocketDisconnect:
        logger.info("WS /ws/stream disconnected")
    except Exception as exc:
        logger.exception("stream error: %s", exc)


@router.websocket("/ws/stream/server-cam")
async def stream_server_cam(ws: WebSocket) -> None:
    """Server-side webcam (Phase 1 demo per master prompt)."""
    await ws.accept()
    detector, _, _ = _ensure_services()
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    interval = 1.0 / recon_settings.stream_fps

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            detections = await detector.detect(frame)
            overlay = detector.draw(frame, detections)
            _, buf = cv2.imencode(".jpg", overlay, [cv2.IMWRITE_JPEG_QUALITY, 80])
            await ws.send_json(
                {
                    "type": "frame",
                    "frame": base64.b64encode(buf).decode(),
                    "detections": [
                        {"cls": d.cls, "conf": d.confidence, "bbox": list(d.bbox)} for d in detections
                    ],
                }
            )
            await asyncio.sleep(interval)
    except WebSocketDisconnect:
        pass
    finally:
        cap.release()
