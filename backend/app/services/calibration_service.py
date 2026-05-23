from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import CalibrationCreate


def create_calibration(db: Session, payload: CalibrationCreate) -> models.CalibrationProfile:
    row = models.CalibrationProfile(
        name=payload.name,
        device_id=payload.device_id,
        pixels_per_mm=payload.pixels_per_mm,
        camera_matrix_json=payload.camera_matrix_json,
        distortion_json=payload.distortion_json,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_calibrations(db: Session, limit: int = 100) -> list[models.CalibrationProfile]:
    stmt = (
        select(models.CalibrationProfile)
        .order_by(models.CalibrationProfile.created_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())
