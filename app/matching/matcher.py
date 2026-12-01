"""Deterministic skill matching and explainable scoring logic."""

from collections.abc import Iterable, Mapping
import math

from app.matching.models import MatchScoreBreakdown, SkillMatchResult
from app.matching.normalizer import collect_candidate_skills, normalize_skills
from app.schemas import CandidateProfile, JobRequirements


def _validate_weights(required_weight: float, preferred_weight: float) -> None:
    if required_weight < 0 or preferred_weight < 0:
        raise ValueError("Skill weights must be non-negative.")
    if not math.isclose(required_weight + preferred_weight, 1.0, rel_tol=1e-6, abs_tol=1e-6):
        raise ValueError("required_weight and preferred_weight must sum to 1.0.")


def _compute_score_breakdown(
    matched_required_count: int,
    total_required_count: int,
    matched_preferred_count: int,
    total_preferred_count: int,
    required_weight: float,
    preferred_weight: float,
) -> MatchScoreBreakdown:
    required_score = (
        round((matched_required_count / total_required_count) * 100.0, 2)
        if total_required_count > 0
        else 100.0
    )
    preferred_score = (
        round((matched_preferred_count / total_preferred_count) * 100.0, 2)
        if total_preferred_count > 0
        else 100.0
    )

    if total_required_count == 0 and total_preferred_count == 0:
        overall_score = 100.0
        explanation = "No required or preferred skills were specified; defaulted overall score to 100.0%."
    elif total_required_count > 0 and total_preferred_count == 0:
        overall_score = required_score
        explanation = (
            f"Matched {matched_required_count}/{total_required_count} required skills "
            f"({required_score}%). No preferred skills specified."
        )
    elif total_required_count == 0 and total_preferred_count > 0:
        overall_score = preferred_score
        explanation = (
            f"Matched {matched_preferred_count}/{total_preferred_count} preferred skills "
            f"({preferred_score}%). No required skills specified."
        )
    else:
        overall_score = round(
            required_score * required_weight + preferred_score * preferred_weight,
            2,
        )
        explanation = (
            f"Matched {matched_required_count}/{total_required_count} required skills "
            f"({required_score}%, weight {required_weight:.0%}) and "
            f"{matched_preferred_count}/{total_preferred_count} preferred skills "
            f"({preferred_score}%, weight {preferred_weight:.0%}) -> "
            f"overall {overall_score}%."
        )

    return MatchScoreBreakdown(
        required_score=required_score,
        preferred_score=preferred_score,
        required_weight=required_weight,
        preferred_weight=preferred_weight,
        overall_score=overall_score,
        explanation=explanation,
    )


def match_skill_lists(
    candidate_skills: Iterable[str],
    required_skills: Iterable[str],
    preferred_skills: Iterable[str] = (),
    *,
    required_weight: float = 0.8,
    preferred_weight: float = 0.2,
    custom_aliases: Mapping[str, str] | None = None,
) -> SkillMatchResult:
    """Compare normalized candidate skills against required and preferred skill lists."""
    _validate_weights(required_weight, preferred_weight)

    norm_candidate = normalize_skills(candidate_skills, custom_aliases=custom_aliases)
    norm_required = normalize_skills(required_skills, custom_aliases=custom_aliases)
    # Remove any skill from preferred if it is already listed as required.
    required_set = set(norm_required)
    norm_preferred = [
        s
        for s in normalize_skills(preferred_skills, custom_aliases=custom_aliases)
        if s not in required_set
    ]

    candidate_set = set(norm_candidate)
    job_set = required_set | set(norm_preferred)

    matched_required = [s for s in norm_required if s in candidate_set]
    missing_required = [s for s in norm_required if s not in candidate_set]

    matched_preferred = [s for s in norm_preferred if s in candidate_set]
    missing_preferred = [s for s in norm_preferred if s not in candidate_set]

    matched_all: list[str] = list(matched_required)
    for skill in matched_preferred:
        if skill not in matched_all:
            matched_all.append(skill)

    additional_candidate = [s for s in norm_candidate if s not in job_set]

    score = _compute_score_breakdown(
        matched_required_count=len(matched_required),
        total_required_count=len(norm_required),
        matched_preferred_count=len(matched_preferred),
        total_preferred_count=len(norm_preferred),
        required_weight=required_weight,
        preferred_weight=preferred_weight,
    )

    return SkillMatchResult(
        matched_required_skills=matched_required,
        matched_preferred_skills=matched_preferred,
        matched_skills=matched_all,
        missing_required_skills=missing_required,
        missing_preferred_skills=missing_preferred,
        additional_candidate_skills=additional_candidate,
        normalized_candidate_skills=norm_candidate,
        normalized_required_skills=norm_required,
        normalized_preferred_skills=norm_preferred,
        score=score,
    )


def match_skills(
    candidate: CandidateProfile,
    job: JobRequirements,
    *,
    required_weight: float = 0.8,
    preferred_weight: float = 0.2,
    custom_aliases: Mapping[str, str] | None = None,
) -> SkillMatchResult:
    """Compare a CandidateProfile against JobRequirements using deterministic skill matching."""
    candidate_skills = collect_candidate_skills(candidate, custom_aliases=custom_aliases)
    return match_skill_lists(
        candidate_skills=candidate_skills,
        required_skills=job.required_skills,
        preferred_skills=job.preferred_skills,
        required_weight=required_weight,
        preferred_weight=preferred_weight,
        custom_aliases=custom_aliases,
    )
