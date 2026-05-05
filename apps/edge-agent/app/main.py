from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import health_router, sessions_router, vision_router

app = FastAPI(
    title="Edge Observer Edge Agent",
    description="Edge runtime API for session lifecycle and local processing",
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
app.include_router(vision_router, prefix="/v1/vision", tags=["vision"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8020, reload=True)
