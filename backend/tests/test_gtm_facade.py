"""GTM facade + API smoke (phased behavior)."""

from __future__ import annotations

from app.core import config
from app.db import models
from app.db.session import SessionLocal


def test_gtm_email_preview_cold_outreach(client):
    r = client.post(
        "/api/v1/gtm/email-sequences/preview",
        json={"lead_id": "lead_api", "sequence_type": "cold_outreach"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["lead_id"] == "lead_api"
    assert len(data["steps"]) == 4
    assert data["steps"][0]["day_offset"] == 0


def test_gtm_pricing_variant_c(client):
    r = client.post(
        "/api/v1/gtm/pricing/test-preview",
        json={
            "variant": "variant_c",
            "baseline_customers": 10,
            "baseline_mrr": 1500.0,
            "baseline_conversion_rate": 0.15,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["variant"] == "variant_c"
    assert body["estimated_customers"] >= 10


def test_mid_phase_persists_rows(monkeypatch, client):
    monkeypatch.setattr(config.settings, "gtm_phase", "mid")
    lead = "lead_mid_persist"
    r = client.post(
        "/api/v1/gtm/email-sequences/preview",
        json={"lead_id": lead, "sequence_type": "demo_followup"},
    )
    assert r.status_code == 200

    db = SessionLocal()
    try:
        count = (
            db.query(models.GtmEmailSequenceRun)
            .filter(models.GtmEmailSequenceRun.lead_id == lead)
            .count()
        )
        assert count == 1
    finally:
        db.close()

    monkeypatch.setattr(config.settings, "gtm_phase", "early")
