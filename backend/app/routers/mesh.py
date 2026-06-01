"""WebSocket /ws/mesh — push reconstructed mesh metadata to Three.js client."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..pipeline.exporter import MeshExporter
from ..pipeline.reconstructor import Fragment, NeuralReconInterface
from ..pipeline.session import get_fragment, get_session, status_dict
from ..recon_config import recon_settings

logger = logging.getLogger(__name__)
router = APIRouter()

_reconstructor: NeuralReconInterface | None = None
_exporter: MeshExporter | None = None


def _services() -> tuple[NeuralReconInterface, MeshExporter]:
    global _reconstructor, _exporter
    if _reconstructor is None:
        _reconstructor = NeuralReconInterface()
    if _exporter is None:
        _exporter = MeshExporter()
    return _reconstructor, _exporter


@router.websocket("/ws/mesh")
async def mesh_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    reconstructor, exporter = _services()
    session = get_session()
    fragment = get_fragment()

    try:
        while True:
            msg = await ws.receive_text()
            if msg == "reconstruct":
                result = reconstructor.reconstruct_fragment(fragment)
                if result is None:
                    await ws.send_json({"type": "mesh", "status": "waiting", "frames": len(fragment.keyframes)})
                    continue

                glb_path, mesh_id = exporter.export_glb(
                    result["verts"], result["faces"], result.get("normals")
                )
                session.last_mesh_id = mesh_id
                session.last_glb_path = str(glb_path)
                await ws.send_json(
                    {
                        "type": "mesh",
                        "status": "ready",
                        "mesh_id": mesh_id,
                        "download_url": f"/api/export/{mesh_id}",
                        "vertices": int(len(result["verts"])),
                        "faces": int(len(result["faces"])),
                        "reconstructor_mode": reconstructor.mode,
                    }
                )
                fragment.keyframes.clear()
            else:
                await ws.send_json({"type": "status", **status_dict()})
            await asyncio.sleep(0.05)
    except WebSocketDisconnect:
        logger.info("WS /ws/mesh disconnected")
