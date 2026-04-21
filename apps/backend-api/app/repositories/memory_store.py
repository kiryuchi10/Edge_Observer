from datetime import datetime, timezone
from uuid import uuid4

from shared_types import (
    EventCreate,
    EventRead,
    SessionCreate,
    SessionRead,
    SessionStatus,
)


class MemoryStore:
    def __init__(self) -> None:
        self.sessions: dict[str, SessionRead] = {}
        self.events: dict[str, EventRead] = {}

    def create_session(self, payload: SessionCreate) -> SessionRead:
        session = SessionRead(
            id=str(uuid4()),
            device_id=payload.device_id,
            camera_id=payload.camera_id,
            operator=payload.operator,
            experiment_type=payload.experiment_type,
            status=SessionStatus.ACTIVE,
            started_at=datetime.now(timezone.utc),
        )
        self.sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> SessionRead | None:
        return self.sessions.get(session_id)

    def list_sessions(self) -> list[SessionRead]:
        return list(self.sessions.values())

    def create_event(self, payload: EventCreate) -> EventRead:
        event = EventRead(
            id=str(uuid4()),
            session_id=payload.session_id,
            event_type=payload.event_type,
            roi_id=payload.roi_id,
            event_score=payload.event_score,
            extracted_text=payload.extracted_text,
            extracted_value=payload.extracted_value,
            unit=payload.unit,
            created_at=datetime.now(timezone.utc),
        )
        self.events[event.id] = event
        return event

    def list_events(self, session_id: str | None = None) -> list[EventRead]:
        if session_id is None:
            return list(self.events.values())
        return [event for event in self.events.values() if event.session_id == session_id]


store = MemoryStore()
