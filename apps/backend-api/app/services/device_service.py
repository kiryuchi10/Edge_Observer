from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import models
from ..schemas.dto import DeviceCreate, DeviceRead, DeviceUpdate


def create_device(db: Session, payload: DeviceCreate) -> models.Device:
    row = models.Device(
        name=payload.name,
        device_type=payload.device_type,
        connection_uri=payload.connection_uri,
        status=payload.status,
        capabilities=payload.capabilities,
        metadata_json=payload.metadata_json,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_device(db: Session, device_id: str) -> models.Device | None:
    return db.get(models.Device, device_id)


def list_devices(db: Session, skip: int = 0, limit: int = 100) -> list[models.Device]:
    stmt = select(models.Device).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def update_device(db: Session, device_id: str, payload: DeviceUpdate) -> models.Device | None:
    row = db.get(models.Device, device_id)
    if row is None:
        return None
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


def to_read(row: models.Device) -> DeviceRead:
    return DeviceRead.model_validate(row)
