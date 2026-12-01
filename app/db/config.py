"""Environment-driven database configuration for PostgreSQL (Supabase) and tests."""

import os
from pathlib import Path
from typing import Annotated
from urllib.parse import urlparse

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.db.exceptions import DatabaseConfigurationError

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs to use the psycopg v3 SQLAlchemy dialect."""
    cleaned = raw_url.strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    return cleaned


def is_remote_postgres_url(database_url: str) -> bool:
    """Return True when the URL targets a non-local PostgreSQL host (e.g. Supabase)."""
    if not database_url.startswith("postgresql"):
        return False
    parsed = urlparse(database_url)
    host = (parsed.hostname or "").lower()
    return host not in ("", "localhost", "127.0.0.1", "::1")


def uses_supabase_transaction_pooler(database_url: str) -> bool:
    """Return True when the URL targets Supabase Supavisor transaction pooler (port 6543)."""
    if not database_url.startswith("postgresql"):
        return False
    parsed = urlparse(database_url)
    return parsed.port == 6543


class DatabaseConfig(BaseModel):
    """Validated database connection configuration (credentials hidden from repr)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    url: NonEmptyStr = Field(repr=False)
    migration_url: NonEmptyStr | None = Field(default=None, repr=False)

    @property
    def effective_migration_url(self) -> str:
        """Return the migration URL, falling back to the primary database URL."""
        return self.migration_url or self.url


def load_database_config(env_file: str | Path | None = None) -> DatabaseConfig:
    """Load database settings from environment variables and optional .env file."""
    if env_file is not None:
        load_dotenv(dotenv_path=env_file, override=True)
    else:
        load_dotenv(override=False)

    raw_url = (os.getenv("DATABASE_URL") or "").strip()
    if not raw_url:
        raise DatabaseConfigurationError(
            "Missing required database configuration: DATABASE_URL."
        )

    raw_migration_url = (os.getenv("DATABASE_MIGRATION_URL") or "").strip()
    return DatabaseConfig(
        url=normalize_database_url(raw_url),
        migration_url=(
            normalize_database_url(raw_migration_url) if raw_migration_url else None
        ),
    )
