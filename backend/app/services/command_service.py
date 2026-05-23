from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import CommandCreate


def create_command(db: Session, payload: CommandCreate) -> models.Command:
    row = models.Command(
        target_device_id=payload.target_device_id,
        command_type=payload.command_type,
        payload_json=payload.payload_json,
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_command(db: Session, command_id: str) -> models.Command | None:
    return db.get(models.Command, command_id)
