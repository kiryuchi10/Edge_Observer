"""Pydantic schemas for GTM preview APIs (email sequences, pricing experiments)."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class EmailSequenceType(str, Enum):
    cold_outreach = "cold_outreach"
    demo_followup = "demo_followup"


class EmailSequencePreviewItem(BaseModel):
    day_offset: int = Field(..., description="Days after start_date")
    subject: str
    template: str
    cta: str
    scheduled_at: datetime


class EmailSequencePreviewRequest(BaseModel):
    lead_id: str = Field(..., min_length=1, description="Opaque lead id for logging/CRM")
    sequence_type: EmailSequenceType
    start_date: datetime | None = Field(
        default=None,
        description="Defaults to UTC now if omitted",
    )


class EmailSequencePreviewResponse(BaseModel):
    lead_id: str
    sequence_type: EmailSequenceType
    steps: list[EmailSequencePreviewItem]


class PricingVariant(str, Enum):
    control = "control"
    variant_a = "variant_a"
    variant_b = "variant_b"
    variant_c = "variant_c"


class PricingTestPreviewRequest(BaseModel):
    variant: PricingVariant
    baseline_customers: int = Field(10, ge=1, le=10_000)
    baseline_mrr: float = Field(1500.0, ge=0)
    baseline_conversion_rate: float = Field(
        0.15,
        ge=0.01,
        le=0.99,
        description="Control conversion rate used as denominator",
    )


class PricingTestPreviewResponse(BaseModel):
    variant: PricingVariant
    estimated_conversion_rate: float
    estimated_customers: int
    estimated_mrr: float
    revenue_change_note: str
