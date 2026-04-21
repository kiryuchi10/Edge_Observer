from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    ACTIVE = "active"
    STOPPED = "stopped"


class SessionStartRequest(BaseModel):
    device_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    operator: Optional[str] = None


class SessionStopRequest(BaseModel):
    reason: Optional[str] = None


class SessionRecord(BaseModel):
    id: str
    device_id: str
    camera_id: str
    operator: Optional[str] = None
    status: SessionStatus
    started_at: datetime
    ended_at: Optional[datetime] = None
    stop_reason: Optional[str] = None

    @classmethod
    def new(cls, payload: SessionStartRequest) -> "SessionRecord":
        return cls(
            id=str(uuid4()),
            device_id=payload.device_id,
            camera_id=payload.camera_id,
            operator=payload.operator,
            status=SessionStatus.ACTIVE,
            started_at=datetime.now(timezone.utc),
        )
