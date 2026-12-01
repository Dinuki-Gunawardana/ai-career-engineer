"""Pydantic request and response schemas for FastAPI endpoints."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.agent import InterviewSession
from app.matching import SkillMatchResult
from app.recommendations import CareerRecommendationReport
from app.schemas import CandidateProfile, JobRequirements

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class HealthResponse(BaseModel):
    """Response payload for GET /api/health."""

    status: str
    database_configured: bool


class CandidateTextRequest(BaseModel):
    """Request payload for extracting a candidate profile from pasted CV text."""

    model_config = ConfigDict(extra="forbid")

    cv_text: NonEmptyStr
    source_filename: NonEmptyStr | None = None


class CandidateResponse(BaseModel):
    """API representation of a persisted CandidateProfile."""

    id: str
    created_at: datetime
    source_filename: str | None = None
    profile: CandidateProfile


class JobCreateRequest(BaseModel):
    """Request payload for creating a job from text or structured requirements."""

    model_config = ConfigDict(extra="forbid")

    job_text: NonEmptyStr | None = None
    requirements: JobRequirements | None = None

    @model_validator(mode="after")
    def validate_exactly_one_source(self) -> "JobCreateRequest":
        """Ensure exactly one of job_text or requirements is provided."""
        if (self.job_text is None) == (self.requirements is None):
            raise ValueError("Provide exactly one of 'job_text' or 'requirements'.")
        return self


class JobResponse(BaseModel):
    """API representation of a persisted JobRequirements record."""

    id: str
    created_at: datetime
    requirements: JobRequirements


class AnalysisCreateRequest(BaseModel):
    """Request payload for running skill matching and recommendations."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: NonEmptyStr
    job_id: NonEmptyStr
    use_llm_recommendations: bool = False


class AnalysisResponse(BaseModel):
    """API representation of a persisted skill match and recommendation analysis."""

    id: str
    candidate_id: str
    job_id: str
    created_at: datetime
    match_result: SkillMatchResult
    recommendations: CareerRecommendationReport


class InterviewCreateRequest(BaseModel):
    """Request payload for starting a new interview session."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: NonEmptyStr
    job_id: NonEmptyStr
    max_questions: int = Field(default=5, ge=1, le=20)


class InterviewAnswerRequest(BaseModel):
    """Request payload for submitting an answer to the current interview question."""

    model_config = ConfigDict(extra="forbid")

    answer: NonEmptyStr


class InterviewSessionResponse(BaseModel):
    """API representation of a persisted InterviewSession."""

    id: str
    candidate_id: str
    job_id: str
    created_at: datetime
    updated_at: datetime
    session: InterviewSession
