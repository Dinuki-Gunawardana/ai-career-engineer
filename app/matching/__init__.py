"""Deterministic skill normalization and matching layer."""

from app.matching.matcher import match_skill_lists, match_skills
from app.matching.models import MatchScoreBreakdown, SkillMatchResult
from app.matching.normalizer import (
    DEFAULT_SKILL_ALIASES,
    collect_candidate_skills,
    normalize_skill,
    normalize_skills,
)

__all__ = [
    "DEFAULT_SKILL_ALIASES",
    "MatchScoreBreakdown",
    "SkillMatchResult",
    "collect_candidate_skills",
    "match_skill_lists",
    "match_skills",
    "normalize_skill",
    "normalize_skills",
]
