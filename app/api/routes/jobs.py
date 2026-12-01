"""Job description extraction and retrieval endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_optional_llm_client
from app.api.schemas import JobCreateRequest, JobResponse
from app.db import get_job, list_jobs, save_job
from app.extractors import extract_job_requirements
from app.llm import LLMClient, LLMConfigurationError
from app.schemas import JobRequirements

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


def _to_job_response(record: object) -> JobResponse:
    return JobResponse(
        id=record.id,  # type: ignore[attr-defined]
        created_at=record.created_at,  # type: ignore[attr-defined]
        requirements=JobRequirements.model_validate(record.requirements_json),  # type: ignore[attr-defined]
    )


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    llm_client: Annotated[LLMClient | None, Depends(get_optional_llm_client)],
) -> JobResponse:
    """Create a job record from raw job text (via LLM extraction) or structured requirements."""
    if body.requirements is not None:
        requirements = body.requirements
    else:
        if llm_client is None:
            raise LLMConfigurationError(
                "Missing required Gemini configuration to extract job requirements."
            )
        requirements = extract_job_requirements(body.job_text or "", llm_client)

    record = save_job(db, requirements)
    return _to_job_response(record)


@router.get("", response_model=list[JobResponse])
def get_jobs(
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[JobResponse]:
    """List persisted job requirements ordered newest first."""
    return [_to_job_response(item) for item in list_jobs(db, limit=limit)]


@router.get("/{job_id}", response_model=JobResponse)
def get_job_by_id(
    job_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> JobResponse:
    """Retrieve a single job record by ID."""
    return _to_job_response(get_job(db, job_id))
