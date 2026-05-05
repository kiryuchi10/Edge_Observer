from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import MeasurementCreate, MeasurementRead
from ...services import measurement_service

router = APIRouter()


@router.post("", response_model=MeasurementRead)
def post_measurement(payload: MeasurementCreate, db: Session = Depends(get_db)) -> MeasurementRead:
    row = measurement_service.create_measurement(db, payload)
    return MeasurementRead.model_validate(row)


@router.get("/{job_id}", response_model=MeasurementRead)
def get_measurement(job_id: str, db: Session = Depends(get_db)) -> MeasurementRead:
    row = measurement_service.get_measurement(db, job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Measurement job not found")
    return MeasurementRead.model_validate(row)
