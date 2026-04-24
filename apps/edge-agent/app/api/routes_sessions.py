from fastapi import APIRouter

from ..models import SessionRecord, SessionStartRequest, SessionStopRequest
from ..services.session_service import session_service

router = APIRouter()


@router.post("/start", response_model=SessionRecord)
async def start_session(payload: SessionStartRequest) -> SessionRecord:
    return session_service.start_session(payload)


@router.post("/{session_id}/stop", response_model=SessionRecord)
async def stop_session(session_id: str, payload: SessionStopRequest) -> SessionRecord:
    return session_service.stop_session(session_id, payload)


@router.get("/{session_id}", response_model=SessionRecord)
async def get_session(session_id: str) -> SessionRecord:
    return session_service.get_session(session_id)


@router.get("/", response_model=list[SessionRecord])
async def list_sessions() -> list[SessionRecord]:
    return session_service.list_sessions()
