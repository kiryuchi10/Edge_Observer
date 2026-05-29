"""
backend/app/api/stream.py
WebSocket endpoint for real-time log streaming and MJPEG webcam preview.
"""

import asyncio
import base64
import json
from typing import Dict

import cv2
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

# Shared state — set by the session manager on startup.
_capture_service = None
_active_jobs: Dict[str, object] = {}


def set_capture_service(svc):
    global _capture_service
    _capture_service = svc


def register_job(session_id: str, job):
    _active_jobs[session_id] = job


@router.websocket("/logs/{session_id}")
async def websocket_logs(ws: WebSocket, session_id: str):
    """
    Stream log lines for a reconstruction session in real time.
    Client receives JSON: {"type": "log", "line": "..."}
    """
    await ws.accept()
    job = _active_jobs.get(session_id)
    if not job:
        await ws.send_text(json.dumps({"type": "error", "message": "session not found"}))
        await ws.close()
        return

    last_idx = 0
    try:
        while True:
            lines = job.log_lines
            if len(lines) > last_idx:
                for line in lines[last_idx:]:
                    await ws.send_text(json.dumps({"type": "log", "line": line}))
                last_idx = len(lines)

            # Send TSDF stats update.
            await ws.send_text(json.dumps({
                "type":           "stats",
                "status":         job.status,
                "fragments_proc": job.fragments_proc,
                "mesh_path":      job.mesh_path,
                "tsdf_stats":     job.tsdf_stats,
            }))

            if job.status in ("completed", "failed"):
                break

            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        pass


@router.websocket("/camera")
async def websocket_camera(ws: WebSocket):
    """
    Stream webcam frames as base64-encoded JPEG thumbnails.
    Client receives JSON: {"type": "frame", "data": "<base64>", "stats": {...}}
    """
    await ws.accept()
    try:
        while True:
            frame = _capture_service.get_latest_frame() if _capture_service else None
            if frame is not None:
                # Downsample for bandwidth efficiency.
                small = cv2.resize(frame, (320, 240))
                _, buf = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 60])
                b64 = base64.b64encode(buf.tobytes()).decode()
                stats = _capture_service.stats if _capture_service else {}
                await ws.send_text(json.dumps({
                    "type":  "frame",
                    "data":  b64,
                    "stats": stats,
                }))
            await asyncio.sleep(0.1)   # ~10 FPS to dashboard
    except WebSocketDisconnect:
        pass
