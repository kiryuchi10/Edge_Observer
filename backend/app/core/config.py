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


settings = Settings()
