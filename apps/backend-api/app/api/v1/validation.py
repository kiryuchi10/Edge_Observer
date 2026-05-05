from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import ValidationGateRequest, ValidationRunCreate, ValidationRunRead
from ...services import validation_gate_service

router = APIRouter()


@router.post("/runs", response_model=ValidationRunRead)
def post_validation_run(payload: ValidationRunCreate, db: Session = Depends(get_db)) -> ValidationRunRead:
    row = validation_gate_service.create_validation_run(db, payload)
    return ValidationRunRead.model_validate(row)


@router.post("/gates/default", response_model=ValidationRunRead)
def post_default_gates(payload: ValidationGateRequest, db: Session = Depends(get_db)) -> ValidationRunRead:
    row = validation_gate_service.run_and_store_default_gates(db, payload)
    return ValidationRunRead.model_validate(row)


@router.get("/runs/{run_id}", response_model=ValidationRunRead)
def get_validation_run(run_id: str, db: Session = Depends(get_db)) -> ValidationRunRead:
    row = validation_gate_service.get_validation_run(db, run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Validation run not found")
    return ValidationRunRead.model_validate(row)
