from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    ACTIVE = "active"
    STOPPED = "stopped"


class EventType(str, Enum):
    VALUE_CHANGE = "value_change"
    STATE_CHANGE = "state_change"
    MOTION = "motion"
    MANUAL_TRIGGER = "manual_trigger"


class SessionCreate(BaseModel):
    device_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    operator: Optional[str] = None
    experiment_type: Optional[str] = None


class SessionStop(BaseModel):
    reason: Optional[str] = None


class SessionRead(BaseModel):
    id: str
    device_id: str
    camera_id: str
    operator: Optional[str] = None
    experiment_type: Optional[str] = None
    status: SessionStatus
    started_at: datetime
    ended_at: Optional[datetime] = None
    stop_reason: Optional[str] = None


class EventCreate(BaseModel):
    session_id: str = Field(min_length=1)
    event_type: EventType
    roi_id: Optional[str] = None
    event_score: float = 0.0
    extracted_text: Optional[str] = None
    extracted_value: Optional[float] = None
    unit: Optional[str] = None


class EventRead(BaseModel):
    id: str
    session_id: str
    event_type: EventType
    roi_id: Optional[str] = None
    event_score: float
    extracted_text: Optional[str] = None
    extracted_value: Optional[float] = None
    unit: Optional[str] = None
    created_at: datetime
