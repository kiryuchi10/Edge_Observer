"""MCP-style tool bridge (Figma, Blender, filesystem, database)."""

from .registry import McpRegistry, get_registry

__all__ = ["McpRegistry", "get_registry"]
