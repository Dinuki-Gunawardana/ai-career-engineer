"""Pydantic models for skill evidence and career recommendations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EvidenceType = Literal["explicit", "inferred"]
EvidenceSection = Literal[
    "skills",
    "experience",
    "projects",
    "certifications",
    "education",
]
RecommendationPriority = Literal["high", "medium", "low"]
GapType = Literal["required", "preferred"]


class SkillEvidence(BaseModel):
    """A single piece of evidence in a candidate profile supporting a skill."""

    model_config = ConfigDict(frozen=True)

    skill: str
    evidence_type: EvidenceType
    source_section: EvidenceSection
    source_label: str
    excerpt: str


class SkillEvidenceReport(BaseModel):
    """Aggregated evidence report for a set of candidate skills."""

    model_config = ConfigDict(frozen=True)

    evidence_by_skill: dict[str, list[SkillEvidence]]
    supported_skills: list[str]
    unsupported_skills: list[str]


class SkillRecommendation(BaseModel):
    """Actionable, gap-grounded recommendation for a missing skill."""

    model_config = ConfigDict(frozen=True)

    target_skill: str
    gap_type: GapType
    priority: RecommendationPriority
    reason: str
    suggested_action: str
    related_experience: list[str] = Field(default_factory=list)


class CareerRecommendationReport(BaseModel):
    """Combined evidence and recommendation output for a candidate-job pair."""

    model_config = ConfigDict(frozen=True)

    job_title: str
    match_score: float = Field(ge=0.0, le=100.0)
    matched_skills_evidence: list[SkillEvidence]
    recommendations: list[SkillRecommendation]
    summary: str
