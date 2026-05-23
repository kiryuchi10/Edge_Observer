from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import SpecDocumentCreate, SpecDocumentRead
from ...services import spec_document_service

router = APIRouter()


@router.post("", response_model=SpecDocumentRead)
def post_spec_document(payload: SpecDocumentCreate, db: Session = Depends(get_db)) -> SpecDocumentRead:
    row = spec_document_service.create_spec_document(db, payload)
    return SpecDocumentRead.model_validate(row)


@router.get("/{doc_id}", response_model=SpecDocumentRead)
def get_spec_document(doc_id: str, db: Session = Depends(get_db)) -> SpecDocumentRead:
    row = spec_document_service.get_spec_document(db, doc_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Spec document not found")
    return SpecDocumentRead.model_validate(row)
