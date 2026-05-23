"""Figma MCP integration (late phase) — official Figma MCP server support."""

from __future__ import annotations

from typing import Any

import httpx

from ...core.config import settings


async def generate_design_late(
    inspection_result: dict[str, Any],
    design_type: str = "report",
) -> dict[str, Any]:
    """Generate design via Figma MCP server or REST API."""
    token = settings.figma_api_token
    file_key = settings.figma_file_key

    if not token or not file_key:
        return {
            "status": "error",
            "message": "FIGMA_API_TOKEN and FIGMA_FILE_KEY are required for Figma integration",
        }

    # Use Figma REST API to fetch file metadata
    url = f"https://api.figma.com/v1/files/{file_key}"
    headers = {"X-Figma-Token": token}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code != 200:
                return {
                    "status": "error",
                    "message": resp.text,
                    "http_status": resp.status_code,
                }

            data = resp.json()
            return {
                "status": "success",
                "phase": "late",
                "design_type": design_type,
                "design_url": f"https://www.figma.com/file/{file_key}",
                "file_name": data.get("name"),
                "file_version": data.get("version"),
                "last_modified": data.get("lastModified"),
                "inspection_result": inspection_result,
            }
    except httpx.RequestError as e:
        return {"status": "error", "message": f"Request failed: {str(e)}"}


async def export_figma_node(
    node_id: str,
    format: str = "png",
    scale: float = 2.0,
) -> dict[str, Any]:
    """Export a Figma node as an image via REST API."""
    token = settings.figma_api_token
    file_key = settings.figma_file_key

    if not token or not file_key:
        return {"status": "error", "message": "FIGMA_API_TOKEN and FIGMA_FILE_KEY required"}

    url = f"https://api.figma.com/v1/images/{file_key}"
    params = {"ids": node_id, "format": format, "scale": scale}
    headers = {"X-Figma-Token": token}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            if resp.status_code != 200:
                return {"status": "error", "message": resp.text, "http_status": resp.status_code}

            data = resp.json()
            images = data.get("images", {})
            if node_id in images:
                return {
                    "status": "success",
                    "node_id": node_id,
                    "image_url": images[node_id],
                    "format": format,
                    "scale": scale,
                }
            else:
                return {"status": "error", "message": f"No image URL for node {node_id}"}
    except httpx.RequestError as e:
        return {"status": "error", "message": f"Request failed: {str(e)}"}