from fastapi import APIRouter, HTTPException

from shared_types import SessionCreate, SessionRead, SessionStop

from ..repositories import store

router = APIRouter()


@router.post("/", response_model=SessionRead)
async def create_session(payload: SessionCreate) -> SessionRead:
    return store.create_session(payload)


@router.post("/start", response_model=SessionRead)
async def start_session(payload: SessionCreate) -> SessionRead:
    return store.create_session(payload)


@router.get("/", response_model=list[SessionRead])
async def list_sessions() -> list[SessionRead]:
    return store.list_sessions()


@router.get("/{session_id}", response_model=SessionRead)
async def get_session(session_id: str) -> SessionRead:
    session = store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.post("/{session_id}/stop", response_model=SessionRead)
async def stop_session(session_id: str, payload: SessionStop) -> SessionRead:
    session = store.stop_session(session_id, payload)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/{session_id}", status_code=204)
async def delete_session(session_id: str) -> None:
    deleted = store.delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
