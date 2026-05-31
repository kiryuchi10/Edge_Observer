from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.aiml_modules import router as aiml_router
from .api.neuralrecon_jobs import router as neuralrecon_jobs_router
from .api.neuralrecon_webcam import router as neuralrecon_webcam_router
from .api.edge_observer import router as edge_observer_router
from .api.routes_blender import router as blender_router
from .api.v1 import api_router
from .api.v1.edge_vision import router as edge_vision_router
from .db.session import init_db
from .integrations.legacy_mvp import register_legacy_mvp_routes
from .integrations.webcam3d_mount import register_webcam3d_routes

REPO_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(REPO_ROOT / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Edge Reader Unified Backend",
    description=(
        "Single server on :8000 — platform /api/v1, edge vision /v1/vision, "
        "webcam3d /api/*, legacy MVP (/ingest, /analysis, /chat)."
    ),
    version="1.3.0",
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
app.include_router(edge_observer_router, prefix="/api")
app.include_router(blender_router)
app.include_router(edge_vision_router)
app.include_router(neuralrecon_jobs_router)
app.include_router(aiml_router)
app.include_router(neuralrecon_webcam_router, prefix="/api")
register_legacy_mvp_routes(app)
register_webcam3d_routes(app)

_mesh_webcam = REPO_ROOT / "backend" / "data" / "neuralrecon_webcam" / "meshes"
_mesh_webcam.mkdir(parents=True, exist_ok=True)
app.mount(
    "/static/neuralrecon_meshes",
    StaticFiles(directory=str(_mesh_webcam)),
    name="neuralrecon-webcam-meshes",
)

_dashboards = REPO_ROOT / "frontend" / "reference-dashboards"
if _dashboards.is_dir():
    app.mount(
        "/dashboards",
        StaticFiles(directory=str(_dashboards), html=True),
        name="reference-dashboards",
    )


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "service": "edge-reader-unified",
        "docs": "/docs",
        "health": "/api/v1/health",
        "webcam3d_health": "/api/health",
        "neuralrecon_dashboard": "/dashboards/neuralrecon_dashboard.html",
        "neuralrecon_webcam_3d_dashboard": "/dashboards/neuralrecon_webcam_3d_dashboard.html",
        "vision3d_mcp_dashboard": "/dashboards/vision3d_mcp_platform_dashboard.html",
        "webcam_reconstruction": "/api/reconstruction/start",
        "webcam_metrics": "/api/metrics/pipeline",
        "aiml_info": "/api/aiml/info",
        "reconstruction_jobs": "/api/jobs",
        "platform": "/api/v1/devices",
        "vision": "/v1/vision/ml-status",
        "gtm": "/api/v1/gtm/email-sequences/preview",
        "mcp": "/api/v1/mcp/capabilities",
        "demo": "/api/v1/demo/skeleton-demo",
        "webcam3d_ui": "http://127.0.0.1:5173/",
        "kpi_ui": "http://127.0.0.1:5180/",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
