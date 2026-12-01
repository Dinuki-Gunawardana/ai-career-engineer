"""SQLAlchemy engine and session management."""

from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.config import (
    is_remote_postgres_url,
    normalize_database_url,
    uses_supabase_transaction_pooler,
)


def build_connect_args(
    database_url: str,
    *,
    use_pooler_settings: bool = False,
) -> dict[str, Any]:
    """Build safe driver connect_args for PostgreSQL (including Supabase) connections."""
    normalized = normalize_database_url(database_url)
    if not normalized.startswith("postgresql"):
        return {}

    connect_args: dict[str, Any] = {}
    if is_remote_postgres_url(normalized) and "sslmode=" not in normalized:
        connect_args["sslmode"] = "require"
    if use_pooler_settings or uses_supabase_transaction_pooler(normalized):
        connect_args["prepare_threshold"] = None
    return connect_args


def create_db_engine(
    database_url: str,
    *,
    echo: bool = False,
    use_pooler_settings: bool = False,
) -> Engine:
    """Create a configured SQLAlchemy Engine for PostgreSQL or test databases."""
    normalized = normalize_database_url(database_url)
    connect_args = build_connect_args(normalized, use_pooler_settings=use_pooler_settings)

    engine_kwargs: dict[str, Any] = {
        "echo": echo,
        "connect_args": connect_args,
    }
    if normalized.startswith("postgresql"):
        engine_kwargs["pool_pre_ping"] = True

    return create_engine(normalized, **engine_kwargs)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a SQLAlchemy sessionmaker bound to the given engine."""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def iter_db_session(
    session_factory: sessionmaker[Session],
) -> Generator[Session, None, None]:
    """Yield a managed SQLAlchemy Session and close it after use."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
