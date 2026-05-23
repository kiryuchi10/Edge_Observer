"""Persist MCP calls for analytics (mid/late phases)."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from ...db import models
from ...db.session import SessionLocal


def persist_mcp_call(method: str, params: dict[str, Any], result: dict[str, Any]) -> None:
    db: Session = SessionLocal()
    try:
        row = models.McpCallLog(
            method=method,
            params_json=json.dumps(params, default=str)[:50_000],
            result_json=json.dumps(result, default=str)[:50_000],
            status=result.get("status", "unknown"),
        )
        db.add(row)
        db.commit()
    finally:
        db.close()
