from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import CadJobCreate, CadJobRead
from ...services import cad_service

router = APIRouter()


@router.post("/jobs", response_model=CadJobRead)
def post_cad_job(payload: CadJobCreate, db: Session = Depends(get_db)) -> CadJobRead:
    row = cad_service.create_cad_job(db, payload)
    return CadJobRead.model_validate(row)


@router.get("/jobs/{job_id}", response_model=CadJobRead)
def get_cad_job(job_id: str, db: Session = Depends(get_db)) -> CadJobRead:
    row = cad_service.get_cad_job(db, job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="CAD job not found")
    return CadJobRead.model_validate(row)
