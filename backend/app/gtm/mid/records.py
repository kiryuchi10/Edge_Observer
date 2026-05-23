"""Persist GTM previews when `GTM_PHASE` is mid or late."""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from ...db import models
from ...schemas.gtm import (
    EmailSequencePreviewItem,
    EmailSequenceType,
    PricingTestPreviewRequest,
    PricingTestPreviewResponse,
)


def persist_email_preview(
    db: Session,
    lead_id: str,
    sequence_type: EmailSequenceType,
    steps: list[EmailSequencePreviewItem],
) -> None:
    payload = [s.model_dump(mode="json") for s in steps]
    row = models.GtmEmailSequenceRun(
        lead_id=lead_id,
        sequence_type=sequence_type.value,
        steps_json=json.dumps(payload, default=str),
    )
    db.add(row)
    db.commit()


def persist_pricing_preview(
    db: Session,
    body: PricingTestPreviewRequest,
    result: PricingTestPreviewResponse,
) -> None:
    row = models.GtmPricingExperimentSnapshot(
        variant=body.variant.value,
        input_json={
            "baseline_customers": body.baseline_customers,
            "baseline_mrr": body.baseline_mrr,
            "baseline_conversion_rate": body.baseline_conversion_rate,
        },
        output_json=result.model_dump(mode="json"),
    )
    db.add(row)
    db.commit()
