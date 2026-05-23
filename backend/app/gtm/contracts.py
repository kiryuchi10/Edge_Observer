"""Contracts for swapping implementations (CRM, ESP, queue) without changing routes."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from ..schemas.gtm import (
    EmailSequencePreviewItem,
    EmailSequenceType,
    PricingTestPreviewResponse,
    PricingVariant,
)


class EmailPreviewBuilder(Protocol):
    def build(
        self,
        lead_id: str,
        sequence_type: EmailSequenceType,
        start_date: datetime | None,
    ) -> list[EmailSequencePreviewItem]:
        ...


class PricingPreviewCalculator(Protocol):
    def calculate(
        self,
        variant: PricingVariant,
        baseline_customers: int,
        baseline_mrr: float,
        baseline_conversion_rate: float,
    ) -> PricingTestPreviewResponse:
        ...
