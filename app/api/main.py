"""FastAPI application factory and ASGI entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.config import load_api_settings
from app.api.dependencies import init_db_state
from app.api.error_handlers import register_exception_handlers
from app.api.routes import analyses, candidates, health, interviews, jobs
from app.db import DatabaseConfigurationError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize database state on startup when configured and dispose on shutdown."""
    try:
        init_db_state(app.state)
    except DatabaseConfigurationError:
        app.state.db_engine = None
        app.state.session_factory = None

    try:
        yield
    finally:
        engine = getattr(app.state, "db_engine", None)
        if engine is not None:
            engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = load_api_settings()

    application = FastAPI(
        title="AI Career Engineer API",
        description="REST API for CV parsing, job extraction, skill matching, recommendations, and interview practice.",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    application.include_router(health.router)
    application.include_router(candidates.router)
    application.include_router(jobs.router)
    application.include_router(analyses.router)
    application.include_router(interviews.router)

    return application


app = create_app()
