"""MCP JSON-RPC bridge under /api/v1/mcp (same process as platform API)."""

from fastapi import APIRouter

from ...mcp.schemas import McpCapabilities, McpRequest, McpResponse
from ...mcp.service import McpService

router = APIRouter()
_service = McpService()


@router.get("/capabilities", response_model=McpCapabilities)
async def mcp_capabilities() -> McpCapabilities:
    return _service.capabilities()


@router.post("", response_model=McpResponse)
async def mcp_rpc(body: McpRequest) -> McpResponse:
    return await _service.handle(body)
