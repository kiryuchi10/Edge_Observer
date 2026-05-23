"""Register MCP method handlers (early stubs → late real integrations)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

Handler = Callable[..., Awaitable[dict[str, Any]]]

_registry: "McpRegistry | None" = None


class McpRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, Handler] = {}

    def register(self, method: str, handler: Handler) -> None:
        self._handlers[method] = handler

    def methods(self) -> list[str]:
        return sorted(self._handlers.keys())

    async def dispatch(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method not in self._handlers:
            raise KeyError(method)
        return await self._handlers[method](**params)


def get_registry() -> McpRegistry:
    global _registry
    if _registry is None:
        from .handlers import register_default_handlers

        _registry = McpRegistry()
        register_default_handlers(_registry)
    return _registry
