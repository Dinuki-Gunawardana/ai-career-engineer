"""FastAPI route modules."""

from app.api.routes import analyses, candidates, health, interviews, jobs

__all__ = [
    "analyses",
    "candidates",
    "health",
    "interviews",
    "jobs",
]
