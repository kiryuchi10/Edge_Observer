from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.v1 import api_router
from .db.session import init_db
from .integrations.legacy_mvp import register_legacy_mvp_routes

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Edge Reader Unified Backend",
    description="Single server: /api/v1 (platform) + optional legacy MVP (/ingest, /analysis, /chat).",
    version="1.1.0",
    openapi_url="/api/v1/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
register_legacy_mvp_routes(app)


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "service": "edge-reader-unified",
        "docs": "/docs",
        "health": "/api/v1/health",
        "platform": "/api/v1/devices",
        "gtm": "/api/v1/gtm/email-sequences/preview",
        "mcp": "/api/v1/mcp/capabilities",
        "demo": "/api/v1/demo/skeleton-demo",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
