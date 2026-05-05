from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import SpecDocumentCreate


def create_spec_document(db: Session, payload: SpecDocumentCreate) -> models.SpecDocument:
    row = models.SpecDocument(
        title=payload.title,
        document_type=payload.document_type,
        source_job_id=payload.source_job_id,
        markdown_body=payload.markdown_body,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_spec_document(db: Session, doc_id: str) -> models.SpecDocument | None:
    return db.get(models.SpecDocument, doc_id)
