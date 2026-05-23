"""JSON-RPC 2.0 shaped request/response for MCP HTTP endpoint."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class McpRequest(BaseModel):
    jsonrpc: str = "2.0"
    method: str
    params: dict[str, Any] = Field(default_factory=dict)
    id: int | str = 1


class McpError(BaseModel):
    code: int
    message: str
    data: dict[str, Any] | None = None


class McpResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: dict[str, Any] | None = None
    error: McpError | None = None
    id: int | str = 1


class McpCapabilities(BaseModel):
    name: str
    version: str
    protocol_version: str
    phase: str
    tools: list[str]
