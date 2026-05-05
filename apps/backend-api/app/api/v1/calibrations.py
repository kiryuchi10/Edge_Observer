from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import CalibrationCreate, CalibrationRead
from ...services import calibration_service

router = APIRouter()


@router.post("", response_model=CalibrationRead)
def post_calibration(payload: CalibrationCreate, db: Session = Depends(get_db)) -> CalibrationRead:
    row = calibration_service.create_calibration(db, payload)
    return CalibrationRead.model_validate(row)


@router.get("", response_model=list[CalibrationRead])
def list_calibrations(limit: int = 100, db: Session = Depends(get_db)) -> list[CalibrationRead]:
    rows = calibration_service.list_calibrations(db, limit=limit)
    return [CalibrationRead.model_validate(r) for r in rows]
