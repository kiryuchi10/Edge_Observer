from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import DeviceCreate, DeviceRead, DeviceUpdate
from ...services import device_service

router = APIRouter()


@router.post("", response_model=DeviceRead)
def create_device(payload: DeviceCreate, db: Session = Depends(get_db)) -> DeviceRead:
    row = device_service.create_device(db, payload)
    return DeviceRead.model_validate(row)


@router.get("", response_model=list[DeviceRead])
def list_devices(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)) -> list[DeviceRead]:
    rows = device_service.list_devices(db, skip=skip, limit=limit)
    return [DeviceRead.model_validate(r) for r in rows]


@router.get("/{device_id}", response_model=DeviceRead)
def get_device(device_id: str, db: Session = Depends(get_db)) -> DeviceRead:
    row = device_service.get_device(db, device_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return DeviceRead.model_validate(row)


@router.patch("/{device_id}", response_model=DeviceRead)
def patch_device(
    device_id: str,
    payload: DeviceUpdate,
    db: Session = Depends(get_db),
) -> DeviceRead:
    row = device_service.update_device(db, device_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return DeviceRead.model_validate(row)
