"""Health check endpoint."""

from fastapi import APIRouter, Request

from app.api.schemas import HealthResponse
from app.db import load_database_config

router = APIRouter(prefix="/api/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    """Check API liveness and whether database configuration is available."""
    db_configured = getattr(request.app.state, "session_factory", None) is not None
    if not db_configured:
        try:
            load_database_config()
            db_configured = True
        except Exception:
            db_configured = False

    return HealthResponse(status="ok", database_configured=db_configured)
