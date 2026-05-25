"""Phase-aware MCP handlers: early stubs, mid audit, late external tools."""

from __future__ import annotations

import logging
from typing import Any

from ..core.config import settings
from .registry import McpRegistry

logger = logging.getLogger(__name__)


def _stub(tool: str, message: str, **extra: Any) -> dict[str, Any]:
    return {
        "status": "stub",
        "tool": tool,
        "phase": settings.mcp_phase,
        "message": message,
        **extra,
    }


async def figma_generate_design(
    inspection_result: dict[str, Any],
    design_type: str = "report",
) -> dict[str, Any]:
    if settings.mcp_phase == "late" and settings.figma_api_token and settings.figma_file_key:
        from .late.figma import generate_design_late

        return await generate_design_late(inspection_result, design_type)
    return _stub(
        "figma/generate-design",
        "Set MCP_PHASE=late and FIGMA_API_TOKEN/FIGMA_FILE_KEY for live Figma.",
        design_type=design_type,
        inspection_result=inspection_result,
    )


async def figma_export_image(
    node_id: str,
    format: str = "png",
    scale: float = 2.0,
) -> dict[str, Any]:
    if settings.mcp_phase == "late" and settings.figma_api_token and settings.figma_file_key:
        from .late.figma import export_figma_node

        return await export_figma_node(node_id, format, scale)
    return _stub(
        "figma/export-image",
        "Set MCP_PHASE=late and FIGMA_API_TOKEN/FIGMA_FILE_KEY for Figma image export.",
        node_id=node_id,
        format=format,
        scale=scale,
    )


async def blender_export_3d(
    pointcloud_data: dict[str, Any],
    export_format: str = "glb",
) -> dict[str, Any]:
    if settings.mcp_phase == "late" and settings.blender_executable_path:
        from .late.blender import export_3d_late

        return await export_3d_late(pointcloud_data, export_format)
    return _stub(
        "blender/export-3d",
        "Set MCP_PHASE=late and BLENDER_EXECUTABLE_PATH for headless Blender export.",
        export_format=export_format,
        vertex_count=len(pointcloud_data.get("vertices", [])),
    )


async def blender_get_version() -> dict[str, Any]:
    if settings.mcp_phase == "late" and settings.blender_executable_path:
        from .late.blender import get_blender_version

        return await get_blender_version()
    return _stub(
        "blender/get-version",
        "Set MCP_PHASE=late and BLENDER_EXECUTABLE_PATH for Blender version check.",
    )


async def mesh_stitch_views(view_clouds: list[dict[str, Any]]) -> dict[str, Any]:
    """Stitch multiple view pointclouds using simplified ICP demo."""
    from apps.edge_agent.app.services.mesh_stitch import stitch_views

    return stitch_views(view_clouds)


async def mesh_generate_demo(n_views: int = 3, points_per_view: int = 150) -> dict[str, Any]:
    """Generate synthetic views for mesh stitching demo."""
    from apps.edge_agent.app.services.mesh_stitch import generate_demo_views

    views = generate_demo_views(n=n_views, points_per_view=points_per_view)
    return {"status": "success", "views": views}


async def filesystem_save_file(path: str, content_base64: str | None = None) -> dict[str, Any]:
    return _stub("filesystem/save-file", "Use platform storage service in production.", path=path)


async def database_log_result(inspection_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _stub("database/log-result", "Persist via measurements/telemetry APIs.", inspection_id=inspection_id, payload=payload)


def register_default_handlers(registry: McpRegistry) -> None:
    registry.register("figma/generate-design", figma_generate_design)
    registry.register("figma/export-image", figma_export_image)
    registry.register("blender/export-3d", blender_export_3d)
    registry.register("blender/get-version", blender_get_version)
    registry.register("mesh/stitch-views", mesh_stitch_views)
    registry.register("mesh/generate-demo", mesh_generate_demo)
    registry.register("filesystem/save-file", filesystem_save_file)
    registry.register("database/log-result", database_log_result)
    logger.info("MCP handlers registered (%s)", settings.mcp_phase)