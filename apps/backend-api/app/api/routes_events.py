from fastapi import APIRouter, HTTPException

from shared_types import EventCreate, EventRead

from ..repositories import store

router = APIRouter()


@router.post("/", response_model=EventRead)
async def create_event(payload: EventCreate) -> EventRead:
    if store.get_session(payload.session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return store.create_event(payload)


@router.get("/", response_model=list[EventRead])
async def list_events(session_id: str | None = None) -> list[EventRead]:
    return store.list_events(session_id=session_id)
