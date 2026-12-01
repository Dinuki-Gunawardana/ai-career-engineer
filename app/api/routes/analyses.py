"""Skill matching and evidence-based recommendation endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_optional_llm_client
from app.api.schemas import AnalysisCreateRequest, AnalysisResponse
from app.db import get_analysis, get_candidate, get_job, save_analysis
from app.llm import LLMClient, LLMConfigurationError
from app.matching import SkillMatchResult, match_skills
from app.recommendations import CareerRecommendationReport, generate_recommendations
from app.schemas import CandidateProfile, JobRequirements

router = APIRouter(prefix="/api/analyses", tags=["Analyses"])


def _to_analysis_response(record: object) -> AnalysisResponse:
    return AnalysisResponse(
        id=record.id,  # type: ignore[attr-defined]
        candidate_id=record.candidate_id,  # type: ignore[attr-defined]
        job_id=record.job_id,  # type: ignore[attr-defined]
        created_at=record.created_at,  # type: ignore[attr-defined]
        match_result=SkillMatchResult.model_validate(record.match_result_json),  # type: ignore[attr-defined]
        recommendations=CareerRecommendationReport.model_validate(
            record.recommendations_json  # type: ignore[attr-defined]
        ),
    )


@router.post("", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
def create_analysis(
    body: AnalysisCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    llm_client: Annotated[LLMClient | None, Depends(get_optional_llm_client)],
) -> AnalysisResponse:
    """Run deterministic skill matching and recommendation generation for a candidate and job."""
    candidate_rec = get_candidate(db, body.candidate_id)
    job_rec = get_job(db, body.job_id)

    candidate = CandidateProfile.model_validate(candidate_rec.profile_json)
    job = JobRequirements.model_validate(job_rec.requirements_json)

    active_llm: LLMClient | None = None
    if body.use_llm_recommendations:
        if llm_client is None:
            raise LLMConfigurationError(
                "Missing required Gemini configuration for LLM recommendations."
            )
        active_llm = llm_client

    match_result = match_skills(candidate, job)
    recommendations = generate_recommendations(
        candidate,
        job,
        match_result,
        llm_client=active_llm,
    )

    record = save_analysis(
        db,
        candidate_id=candidate_rec.id,
        job_id=job_rec.id,
        match_result=match_result,
        recommendations=recommendations,
    )
    return _to_analysis_response(record)


@router.get("/{analysis_id}", response_model=AnalysisResponse)
def get_analysis_by_id(
    analysis_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> AnalysisResponse:
    """Retrieve a persisted skill match and recommendation analysis by ID."""
    return _to_analysis_response(get_analysis(db, analysis_id))
