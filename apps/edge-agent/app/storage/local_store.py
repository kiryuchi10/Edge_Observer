from datetime import datetime, timezone

from ..models import SessionRecord, SessionStatus, SessionStopRequest


class LocalStore:
    def __init__(self) -> None:
        self.sessions: dict[str, SessionRecord] = {}

    def save_session(self, session: SessionRecord) -> SessionRecord:
        self.sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> SessionRecord | None:
        return self.sessions.get(session_id)

    def list_sessions(self) -> list[SessionRecord]:
        return list(self.sessions.values())

    def stop_session(self, session_id: str, payload: SessionStopRequest) -> SessionRecord | None:
        session = self.sessions.get(session_id)
        if session is None:
            return None
        session.status = SessionStatus.STOPPED
        session.ended_at = datetime.now(timezone.utc)
        session.stop_reason = payload.reason
        self.sessions[session_id] = session
        return session


store = LocalStore()
