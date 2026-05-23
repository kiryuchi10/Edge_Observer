"""Replace logging with Celery / Cloud Tasks + SendGrid in production `late` mode."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def dispatch_sequence_hook(lead_id: str, step_count: int) -> None:
    """Enqueue outbound work — stub logs only."""
    logger.info("gtm.late.dispatch stub lead_id=%s step_count=%s", lead_id, step_count)
