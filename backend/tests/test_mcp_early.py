"""MCP bridge early-phase tests."""

from app.core import config


def test_mcp_capabilities(client):
    r = client.get("/api/v1/mcp/capabilities")
    assert r.status_code == 200
    data = r.json()
    assert "figma/generate-design" in data["tools"]
    assert data["phase"] == "early"


def test_mcp_figma_stub(client):
    r = client.post(
        "/api/v1/mcp",
        json={
            "jsonrpc": "2.0",
            "method": "figma/generate-design",
            "params": {"inspection_result": {"device_id": "d1", "pass_fail": "PASS"}, "design_type": "report"},
            "id": 1,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["result"]["status"] == "stub"


def test_mcp_mid_audit_persist(client, monkeypatch):
    monkeypatch.setattr(config.settings, "mcp_phase", "mid")
    r = client.post(
        "/api/v1/mcp",
        json={
            "jsonrpc": "2.0",
            "method": "database/log-result",
            "params": {"inspection_id": "insp_1", "payload": {"ok": True}},
            "id": 2,
        },
    )
    assert r.status_code == 200
    from app.db import models
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        assert db.query(models.McpCallLog).filter(models.McpCallLog.method == "database/log-result").count() >= 1
    finally:
        db.close()
    monkeypatch.setattr(config.settings, "mcp_phase", "early")
