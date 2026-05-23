from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import CadJobCreate


def create_cad_job(db: Session, payload: CadJobCreate) -> models.CadJob:
    row = models.CadJob(
        measurement_job_id=payload.measurement_job_id,
        shape_type=payload.shape_type,
        parameters_json=payload.parameters_json,
        blender_script=payload.blender_script,
        export_path=payload.export_path,
        export_format=payload.export_format,
        status=payload.status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_cad_job(db: Session, job_id: str) -> models.CadJob | None:
    return db.get(models.CadJob, job_id)
