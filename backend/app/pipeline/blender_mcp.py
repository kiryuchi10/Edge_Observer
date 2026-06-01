"""BlenderMCP TCP JSON client (matches vendor blender-mcp addon protocol)."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from ..recon_config import recon_settings

logger = logging.getLogger(__name__)


class BlenderMCPClient:
    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.host = host or recon_settings.blender_host
        self.port = port or recon_settings.blender_port
        self.timeout = timeout

    async def _send_command(self, command_type: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = {"type": command_type, "params": params or {}}

        def _sync() -> dict[str, Any]:
            import socket

            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            try:
                sock.connect((self.host, self.port))
                sock.sendall(json.dumps(payload).encode("utf-8"))
                chunks = []
                while True:
                    chunk = sock.recv(8192)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    try:
                        return json.loads(b"".join(chunks).decode("utf-8"))
                    except json.JSONDecodeError:
                        continue
                return {"status": "error", "message": "empty response"}
            finally:
                sock.close()

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _sync)

    async def execute_code(self, code: str) -> dict[str, Any]:
        return await self._send_command("execute_code", {"code": code})

    async def get_scene_info(self) -> dict[str, Any]:
        return await self._send_command("get_scene_info")

    async def import_glb(
        self,
        glb_path: Path,
        object_name: str = "ReconObject",
        location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> bool:
        path = glb_path.resolve()
        code = f'''
import bpy
bpy.ops.import_scene.gltf(filepath=r"{path.as_posix()}")
obj = bpy.context.selected_objects[0] if bpy.context.selected_objects else None
if obj:
    obj.name = "{object_name}"
    obj.location = {location}
'''
        result = await self.execute_code(code)
        ok = result.get("status") == "success" or result.get("result") is not None
        if not ok:
            logger.warning("BlenderMCP import failed: %s", result)
        return ok
