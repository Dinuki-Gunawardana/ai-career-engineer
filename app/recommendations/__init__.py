"""Evidence extraction and career recommendation layer."""

from app.recommendations.evidence import extract_skill_evidence
from app.recommendations.exceptions import RecommendationError
from app.recommendations.models import (
    CareerRecommendationReport,
    EvidenceSection,
    EvidenceType,
    GapType,
    RecommendationPriority,
    SkillEvidence,
    SkillEvidenceReport,
    SkillRecommendation,
)
from app.recommendations.recommender import generate_recommendations

__all__ = [
    "CareerRecommendationReport",
    "EvidenceSection",
    "EvidenceType",
    "GapType",
    "RecommendationError",
    "RecommendationPriority",
    "SkillEvidence",
    "SkillEvidenceReport",
    "SkillRecommendation",
    "extract_skill_evidence",
    "generate_recommendations",
]
