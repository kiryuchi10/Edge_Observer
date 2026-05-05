from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import MeasurementCreate


def create_measurement(db: Session, payload: MeasurementCreate) -> models.MeasurementJob:
    row = models.MeasurementJob(
        source_type=payload.source_type,
        image_path=payload.image_path,
        calibration_id=payload.calibration_id,
        result_json=payload.result_json,
        confidence=payload.confidence,
        status=payload.status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_measurement(db: Session, job_id: str) -> models.MeasurementJob | None:
    return db.get(models.MeasurementJob, job_id)
