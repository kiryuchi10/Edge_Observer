from pathlib import Path
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Add shared package path for local development.
ROOT_DIR = Path(__file__).resolve().parents[3]
SHARED_TYPES_PATH = ROOT_DIR / "packages" / "shared-types"
if str(SHARED_TYPES_PATH) not in sys.path:
    sys.path.insert(0, str(SHARED_TYPES_PATH))

from .api import events_router, health_router, sessions_router

app = FastAPI(
    title="Edge Observer Backend API",
    description="Core CRUD API skeleton for sessions and events",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, tags=["health"])
app.include_router(sessions_router, prefix="/v1/sessions", tags=["sessions"])
app.include_router(events_router, prefix="/v1/events", tags=["events"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8010, reload=True)
