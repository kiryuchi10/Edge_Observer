"""Application service for GTM use-cases; routes stay thin."""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from ..core.config import settings
from ..schemas.gtm import (
    EmailSequencePreviewRequest,
    EmailSequencePreviewResponse,
    PricingTestPreviewRequest,
    PricingTestPreviewResponse,
)
from .early.email_sequences import EmailSequenceEngine
from .early.pricing import PricingImpactEngine
from .late.hooks import dispatch_sequence_hook
from .mid.records import persist_email_preview, persist_pricing_preview

logger = logging.getLogger(__name__)


class GtmFacade:
    """Orchestrates early/mid/late behavior based on :attr:`settings.gtm_phase`."""

    def __init__(self) -> None:
        self._sequences = EmailSequenceEngine()
        self._pricing = PricingImpactEngine()

    def preview_email_sequence(
        self,
        body: EmailSequencePreviewRequest,
        db: Session,
    ) -> EmailSequencePreviewResponse:
        steps = self._sequences.build(body.lead_id, body.sequence_type, body.start_date)

        phase = settings.gtm_phase
        if phase in ("mid", "late"):
            persist_email_preview(db, body.lead_id, body.sequence_type, steps)
            logger.debug("gtm.mid persisted email preview lead_id=%s", body.lead_id)
        if phase == "late":
            dispatch_sequence_hook(body.lead_id, len(steps))

        return EmailSequencePreviewResponse(
            lead_id=body.lead_id,
            sequence_type=body.sequence_type,
            steps=steps,
        )

    def preview_pricing_test(
        self,
        body: PricingTestPreviewRequest,
        db: Session,
    ) -> PricingTestPreviewResponse:
        result = self._pricing.calculate(
            body.variant,
            body.baseline_customers,
            body.baseline_mrr,
            body.baseline_conversion_rate,
        )

        phase = settings.gtm_phase
        if phase in ("mid", "late"):
            persist_pricing_preview(db, body, result)

        return result
