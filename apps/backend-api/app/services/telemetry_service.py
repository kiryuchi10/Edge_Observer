from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import TelemetryCreate


def record_telemetry(db: Session, payload: TelemetryCreate) -> models.TelemetryEvent:
    row = models.TelemetryEvent(
        device_id=payload.device_id,
        metric_name=payload.metric_name,
        metric_value=payload.metric_value,
        unit=payload.unit,
        payload_json=payload.payload_json,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_telemetry(
    db: Session,
    device_id: str | None = None,
    skip: int = 0,
    limit: int = 200,
) -> list[models.TelemetryEvent]:
    stmt = select(models.TelemetryEvent).order_by(models.TelemetryEvent.created_at.desc())
    if device_id:
        stmt = stmt.where(models.TelemetryEvent.device_id == device_id)
    stmt = stmt.offset(skip).limit(limit)
    return list(db.scalars(stmt).all())
