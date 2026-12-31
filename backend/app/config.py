"""Application configuration loaded from environment variables with safe local defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")


def _resolve_path(raw: str | None, default_relative: str) -> Path:
    value = (raw or default_relative).strip()
    path = Path(value)
    return path if path.is_absolute() else REPO_ROOT / path


def _parse_origins(raw: str | None) -> tuple[str, ...]:
    default = "http://localhost:5173,http://127.0.0.1:5173"
    items = [origin.strip() for origin in (raw or default).split(",") if origin.strip()]
    return tuple(items)


@dataclass(frozen=True)
class Settings:
    app_env: str
    api_host: str
    api_port: int
    original_data_path: Path
    working_db_path: Path
    cors_origins: tuple[str, ...]


def get_settings() -> Settings:
    """Return runtime settings from the current environment."""
    return Settings(
        app_env=os.getenv("APP_ENV", "local"),
        api_host=os.getenv("API_HOST", "127.0.0.1"),
        api_port=int(os.getenv("API_PORT", "8000")),
        original_data_path=_resolve_path(
            os.getenv("ORIGINAL_DATA_PATH"),
            "data/original/mock-input.json",
        ),
        working_db_path=_resolve_path(
            os.getenv("WORKING_DB_PATH"),
            "data/working/applications.db",
        ),
        cors_origins=_parse_origins(os.getenv("CORS_ORIGINS")),
    )
