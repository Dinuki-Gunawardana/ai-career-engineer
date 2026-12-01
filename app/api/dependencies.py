"""FastAPI dependency providers for DB sessions, LLM clients, and agents."""

from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session, sessionmaker

from app.agent import InterviewAgent
from app.db import (
    create_db_engine,
    create_session_factory,
    iter_db_session,
    load_database_config,
)
from app.llm import GeminiClient, LLMClient, load_gemini_config


def init_db_state(app_state: object) -> None:
    """Initialize SQLAlchemy engine and session factory if DATABASE_URL is configured."""
    cfg = load_database_config()
    engine = create_db_engine(cfg.url)
    app_state.db_engine = engine  # type: ignore[attr-defined]
    app_state.session_factory = create_session_factory(engine)  # type: ignore[attr-defined]


def get_db(request: Request) -> Generator[Session, None, None]:
    """Yield a SQLAlchemy Session for the current request."""
    session_factory: sessionmaker[Session] | None = getattr(
        request.app.state, "session_factory", None
    )
    if session_factory is None:
        init_db_state(request.app.state)
        session_factory = request.app.state.session_factory

    yield from iter_db_session(session_factory)


def get_llm_client() -> LLMClient:
    """Create a configured GeminiClient for endpoints that require an LLM."""
    config = load_gemini_config()
    return GeminiClient(config)


def get_optional_llm_client() -> LLMClient | None:
    """Return a configured GeminiClient when available, otherwise None."""
    try:
        return get_llm_client()
    except Exception:
        return None


def get_interview_agent(
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> InterviewAgent:
    """Provide an InterviewAgent wired to the configured LLMClient."""
    return InterviewAgent(llm_client)
