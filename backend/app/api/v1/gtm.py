"""Thin GTM routes; orchestration in :class:`app.gtm.facade.GtmFacade`."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...gtm.facade import GtmFacade
from ...schemas.gtm import (
    EmailSequencePreviewRequest,
    EmailSequencePreviewResponse,
    PricingTestPreviewRequest,
    PricingTestPreviewResponse,
)

router = APIRouter()
_facade = GtmFacade()


@router.post(
    "/email-sequences/preview",
    response_model=EmailSequencePreviewResponse,
    summary="Preview scheduled email steps (phase-aware persistence)",
)
async def preview_email_sequence(
    body: EmailSequencePreviewRequest,
    db: Session = Depends(get_db),
) -> EmailSequencePreviewResponse:
    return _facade.preview_email_sequence(body, db)


@router.post(
    "/pricing/test-preview",
    response_model=PricingTestPreviewResponse,
    summary="Preview MRR/customer lift vs baseline (phase-aware persistence)",
)
async def preview_pricing_test(
    body: PricingTestPreviewRequest,
    db: Session = Depends(get_db),
) -> PricingTestPreviewResponse:
    return _facade.preview_pricing_test(body, db)
