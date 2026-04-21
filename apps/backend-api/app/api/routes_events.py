from fastapi import APIRouter

from shared_types import EventCreate, EventRead

from ..repositories.memory_store import store

router = APIRouter()


@router.post("/", response_model=EventRead)
async def create_event(payload: EventCreate) -> EventRead:
    return store.create_event(payload)


@router.get("/", response_model=list[EventRead])
async def list_events(session_id: str | None = None) -> list[EventRead]:
    return store.list_events(session_id=session_id)
