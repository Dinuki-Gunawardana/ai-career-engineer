"""Pydantic models for deterministic skill matching results."""

from pydantic import BaseModel, ConfigDict, Field


class MatchScoreBreakdown(BaseModel):
    """Explainable breakdown of a candidate-to-job skill match score."""

    model_config = ConfigDict(frozen=True)

    required_score: float = Field(ge=0.0, le=100.0)
    preferred_score: float = Field(ge=0.0, le=100.0)
    required_weight: float = Field(ge=0.0, le=1.0)
    preferred_weight: float = Field(ge=0.0, le=1.0)
    overall_score: float = Field(ge=0.0, le=100.0)
    explanation: str


class SkillMatchResult(BaseModel):
    """Structured result comparing candidate skills against job requirements."""

    model_config = ConfigDict(frozen=True)

    matched_required_skills: list[str]
    matched_preferred_skills: list[str]
    matched_skills: list[str]
    missing_required_skills: list[str]
    missing_preferred_skills: list[str]
    additional_candidate_skills: list[str]
    normalized_candidate_skills: list[str]
    normalized_required_skills: list[str]
    normalized_preferred_skills: list[str]
    score: MatchScoreBreakdown
