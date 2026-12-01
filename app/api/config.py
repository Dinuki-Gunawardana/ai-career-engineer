"""FastAPI application settings loaded from environment variables."""

import os

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict

DEFAULT_MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
DEFAULT_CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


class APISettings(BaseModel):
    """Runtime settings for the FastAPI application."""

    model_config = ConfigDict(frozen=True)

    cors_origins: list[str]
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES


def load_api_settings() -> APISettings:
    """Load CORS and upload settings from environment variables."""
    load_dotenv(override=False)
    raw_origins = (os.getenv("CORS_ORIGINS") or "").strip()
    if raw_origins:
        origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    else:
        origins = list(DEFAULT_CORS_ORIGINS)

    return APISettings(cors_origins=origins)
