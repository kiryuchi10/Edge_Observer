"""
Mount legacy `apps.backend` (MVP: ingest, analysis, chat) into the unified server.

The legacy package lives under the repository `apps/backend/` and is included
as optional routes so a single Uvicorn process can serve both:
- `/api/v1/*`  (device registry, telemetry, validation, …)
- `/ingest`, `/analysis`, `/chat`, `/healthz` (multimodal MVP)
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from fastapi import FastAPI

logger = logging.getLogger(__name__)


def register_legacy_mvp_routes(app: FastAPI) -> bool:
    """
    Returns True if legacy routes were registered, False if import failed.
    """
    # app/integrations/legacy_mvp.py -> parents[4] = repository root (edge_reader)
    repo_root = Path(__file__).resolve().parents[4]
    root_str = str(repo_root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)

    try:
        from apps.backend.api.routes_analysis import router as analysis_router
        from apps.backend.api.routes_chat import router as chat_router
        from apps.backend.api.routes_health import router as mvp_health_router
        from apps.backend.api.routes_ingest import router as ingest_router
    except ImportError as exc:
        logger.warning("Legacy MVP routes not mounted: %s", exc)
        return False

    app.include_router(mvp_health_router, tags=["legacy-mvp"])
    app.include_router(ingest_router, prefix="/ingest", tags=["legacy-mvp"])
    app.include_router(analysis_router, prefix="/analysis", tags=["legacy-mvp"])
    app.include_router(chat_router, prefix="/chat", tags=["legacy-mvp"])
    logger.info("Legacy MVP routes mounted under /ingest, /analysis, /chat, /healthz")
    return True
