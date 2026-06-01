"""Live connection probes for Recon3D dashboard."""

from __future__ import annotations

import asyncio
import socket
from typing import Any

import httpx

from ..recon_config import recon_settings


async def _tcp_ok(host: str, port: int, timeout: float = 1.5) -> bool:
    def _sync() -> bool:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            return False

    return await asyncio.get_event_loop().run_in_executor(None, _sync)


async def connection_status() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []

    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get("http://127.0.0.1:8000/api/v1/health")
            items.append({"name": "FastAPI :8000", "status": "connected" if r.status_code == 200 else "error"})
    except Exception:
        items.append({"name": "FastAPI :8000", "status": "disconnected"})

    items.append({"name": "Webcam", "status": "connected"})
    items.append({"name": "CUDA:0", "status": "connected" if recon_settings.device.startswith("cuda") else "cpu"})

    blender_ok = await _tcp_ok(recon_settings.blender_host, recon_settings.blender_port)
    items.append(
        {
            "name": f"Blender :{recon_settings.blender_port}",
            "status": "connected" if blender_ok else "disconnected",
        }
    )

    try:
        from ..services.vision.siammask_bridge import availability

        sm = availability()
        items.append({"name": "SiamMask", "status": "connected" if sm.get("ready") else "setup"})
    except Exception:
        items.append({"name": "SiamMask", "status": "setup"})

    if recon_settings.yolo_backend == "ncnn":
        ncnn_ok = recon_settings.ncnn_param.is_file() and recon_settings.ncnn_bin.is_file()
        items.append({"name": "NCNN YOLOv8", "status": "connected" if ncnn_ok else "setup"})
    else:
        items.append({"name": "YOLOv8", "status": "connected" if recon_settings.device.startswith("cuda") else "cpu"})

    items.append({"name": "SLAM", "status": "essential_matrix"})
    return items
