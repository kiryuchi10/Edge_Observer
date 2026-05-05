from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import TelemetryCreate, TelemetryRead
from ...services import telemetry_service

router = APIRouter()


@router.post("", response_model=TelemetryRead)
def post_telemetry(payload: TelemetryCreate, db: Session = Depends(get_db)) -> TelemetryRead:
    row = telemetry_service.record_telemetry(db, payload)
    return TelemetryRead.model_validate(row)


@router.get("", response_model=list[TelemetryRead])
def get_telemetry(
    device_id: str | None = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
) -> list[TelemetryRead]:
    rows = telemetry_service.list_telemetry(db, device_id=device_id, skip=skip, limit=limit)
    return [TelemetryRead.model_validate(r) for r in rows]
