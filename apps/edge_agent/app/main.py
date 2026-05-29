"""Edge agent — on-device vision stub for KPI webcam demo (:8020)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import vision

app = FastAPI(
    title="SmartInspect Edge Agent",
    description="YOLO / Mask R-CNN vision endpoints (stub or ML)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(vision.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "edge-agent"}


@app.get("/healthz")
async def healthz() -> dict[str, bool]:
    return {"ok": True}
