from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.dto import CommandCreate, CommandRead
from ...services import command_service

router = APIRouter()


@router.post("", response_model=CommandRead)
def post_command(payload: CommandCreate, db: Session = Depends(get_db)) -> CommandRead:
    row = command_service.create_command(db, payload)
    return CommandRead.model_validate(row)


@router.get("/{command_id}", response_model=CommandRead)
def get_command(command_id: str, db: Session = Depends(get_db)) -> CommandRead:
    row = command_service.get_command(db, command_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Command not found")
    return CommandRead.model_validate(row)
