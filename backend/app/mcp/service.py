"""Orchestrate MCP dispatch + optional mid-phase audit."""

from __future__ import annotations

import logging
from typing import Any

from ..core.config import settings
from .registry import get_registry
from .schemas import McpCapabilities, McpError, McpRequest, McpResponse

logger = logging.getLogger(__name__)

METHOD_NOT_FOUND = -32601
INTERNAL_ERROR = -32603


class McpService:
    def capabilities(self) -> McpCapabilities:
        reg = get_registry()
        return McpCapabilities(
            name="SmartInspect MCP Bridge",
            version="0.1.0",
            protocol_version=settings.mcp_protocol_version,
            phase=settings.mcp_phase,
            tools=reg.methods(),
        )

    async def handle(self, request: McpRequest) -> McpResponse:
        if not settings.mcp_enabled:
            return McpResponse(
                id=request.id,
                error=McpError(code=INTERNAL_ERROR, message="MCP is disabled (MCP_ENABLED=false)"),
            )

        reg = get_registry()
        try:
            result = await reg.dispatch(request.method, request.params)
        except KeyError:
            return McpResponse(
                id=request.id,
                error=McpError(code=METHOD_NOT_FOUND, message=f"Method not found: {request.method}"),
            )
        except Exception as exc:
            logger.exception("MCP handler error method=%s", request.method)
            return McpResponse(
                id=request.id,
                error=McpError(code=INTERNAL_ERROR, message=str(exc)),
            )

        if settings.mcp_phase in ("mid", "late"):
            from .mid.audit import persist_mcp_call

            persist_mcp_call(request.method, request.params, result)

        return McpResponse(id=request.id, result=result)
