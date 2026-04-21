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


@router.get("/{event_id}", response_model=EventRead)
async def get_event(event_id: str) -> EventRead:
    event = store.get_event(event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.delete("/{event_id}", status_code=204)
async def delete_event(event_id: str) -> None:
    deleted = store.delete_event(event_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Event not found")
