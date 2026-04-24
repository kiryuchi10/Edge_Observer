from fastapi import HTTPException

from ..models import SessionRecord, SessionStartRequest, SessionStopRequest
from ..storage.local_store import store


class SessionService:
    def start_session(self, payload: SessionStartRequest) -> SessionRecord:
        session = SessionRecord.new(payload)
        return store.save_session(session)

    def stop_session(self, session_id: str, payload: SessionStopRequest) -> SessionRecord:
        session = store.stop_session(session_id, payload)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return session

    def get_session(self, session_id: str) -> SessionRecord:
        session = store.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return session

    def list_sessions(self) -> list[SessionRecord]:
        return store.list_sessions()


session_service = SessionService()
