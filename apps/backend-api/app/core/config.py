from pathlib import Path

from pydantic import Field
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


settings = Settings()
