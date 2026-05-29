from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT = Path(__file__).resolve().parents[2]
_DATA = _ROOT / "data"
_DATA.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = Field(
        default=f"sqlite:///{_DATA / 'backend.db'}",
        description="SQLAlchemy database URL (SQLite default).",
    )
    api_v1_prefix: str = "/api/v1"
    gtm_phase: Literal["early", "mid", "late"] = Field(
        default="early",
        description="GTM rollout: early=preview only, mid=+DB snapshots, late=+dispatch hook",
        validation_alias=AliasChoices("GTM_PHASE", "gtm_phase"),
    )

    mcp_enabled: bool = Field(default=True, validation_alias=AliasChoices("MCP_ENABLED", "mcp_enabled"))
    mcp_phase: Literal["early", "mid", "late"] = Field(
        default="early",
        validation_alias=AliasChoices("MCP_PHASE", "mcp_phase"),
    )
    mcp_protocol_version: str = Field(
        default="2024-11-05",
        validation_alias=AliasChoices("MCP_PROTOCOL_VERSION", "mcp_protocol_version"),
    )
    figma_api_token: str | None = Field(default=None, validation_alias=AliasChoices("FIGMA_API_TOKEN", "figma_api_token"))
    figma_file_key: str | None = Field(default=None, validation_alias=AliasChoices("FIGMA_FILE_KEY", "figma_file_key"))
    blender_executable_path: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "BLENDER_EXECUTABLE_PATH",
            "BLENDER_EXECUTABLE",
            "blender_executable_path",
        ),
    )
    allow_local_file_open: bool = Field(
        default=True,
        validation_alias=AliasChoices("ALLOW_LOCAL_FILE_OPEN", "allow_local_file_open"),
    )
    models_3d_dir: str = Field(
        default=str(_DATA / "models_3d"),
        validation_alias=AliasChoices("MODELS_3D_DIR", "models_3d_dir"),
    )


settings = Settings()
