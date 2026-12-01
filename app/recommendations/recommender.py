"""Career recommendation generation grounded in skill gaps and candidate evidence."""

import json

from pydantic import BaseModel, ConfigDict, Field

from app.llm import LLMClient, LLMError
from app.matching import SkillMatchResult, match_skills
from app.recommendations.evidence import extract_skill_evidence
from app.recommendations.exceptions import RecommendationError
from app.recommendations.models import (
    CareerRecommendationReport,
    GapType,
    SkillEvidence,
    SkillRecommendation,
)
from app.schemas import CandidateProfile, JobRequirements

_RECOMMENDATION_SYSTEM_INSTRUCTION = (
    "You are a career engineering advisor. "
    "Generate practical, honest recommendations for each missing skill listed in the input. "
    "Never claim or imply that the candidate already possesses a missing skill. "
    "Ground each recommendation in the target job's context and the candidate's existing roles or projects."
)


class _LLMRecommendationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_skill: str
    reason: str
    suggested_action: str


class _LLMRecommendationBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recommendations: list[_LLMRecommendationItem] = Field(default_factory=list)
    summary: str


def _collect_related_experience(candidate: CandidateProfile) -> list[str]:
    related: list[str] = []
    for exp in candidate.experience:
        if exp.skills_used:
            skills_text = ", ".join(exp.skills_used[:5])
            related.append(f"{exp.role} @ {exp.company} ({skills_text})")
        else:
            related.append(f"{exp.role} @ {exp.company}")
    for project in candidate.projects:
        if project.technologies:
            tech_text = ", ".join(project.technologies[:5])
            related.append(f"Project: {project.name} ({tech_text})")
        else:
            related.append(f"Project: {project.name}")
    return related


def _build_deterministic_recommendation(
    skill: str,
    gap_type: GapType,
    job: JobRequirements,
    related_experience: list[str],
) -> SkillRecommendation:
    priority = "high" if gap_type == "required" else "medium"
    requirement_label = "required" if gap_type == "required" else "preferred"
    reason = f"'{skill}' is listed as a {requirement_label} skill for {job.title}."

    if related_experience:
        anchor = related_experience[0]
        suggested_action = (
            f"Build hands-on experience with '{skill}' by extending or complementing "
            f"your existing work ({anchor}) and documenting measurable outcomes."
        )
    else:
        suggested_action = (
            f"Complete a focused project or hands-on exercise using '{skill}' "
            f"aligned with {job.title} responsibilities."
        )

    return SkillRecommendation(
        target_skill=skill,
        gap_type=gap_type,
        priority=priority,
        reason=reason,
        suggested_action=suggested_action,
        related_experience=related_experience[:3],
    )


def _build_anonymized_prompt(
    candidate: CandidateProfile,
    job: JobRequirements,
    missing_required: list[str],
    missing_preferred: list[str],
    related_experience: list[str],
) -> str:
    payload = {
        "job_title": job.title,
        "responsibilities": job.responsibilities[:6],
        "missing_required_skills": missing_required,
        "missing_preferred_skills": missing_preferred,
        "candidate_background_summary": candidate.headline or candidate.summary,
        "candidate_existing_skills": candidate.skills,
        "related_experience": related_experience[:5],
    }
    return (
        "Generate one concise recommendation for each skill in missing_required_skills "
        "and missing_preferred_skills.\n\n"
        f"CONTEXT:\n{json.dumps(payload, indent=2)}"
    )


def generate_recommendations(
    candidate: CandidateProfile,
    job: JobRequirements,
    match_result: SkillMatchResult | None = None,
    *,
    llm_client: LLMClient | None = None,
) -> CareerRecommendationReport:
    """Generate evidence-backed career recommendations from candidate and job data."""
    resolved_match = match_result if match_result is not None else match_skills(candidate, job)
    evidence_report = extract_skill_evidence(candidate, resolved_match.matched_skills)

    matched_evidence: list[SkillEvidence] = []
    for skill in resolved_match.matched_skills:
        matched_evidence.extend(evidence_report.evidence_by_skill.get(skill, []))

    related_experience = _collect_related_experience(candidate)

    gap_specs: list[tuple[str, GapType]] = [
        *((skill, "required") for skill in resolved_match.missing_required_skills),
        *((skill, "preferred") for skill in resolved_match.missing_preferred_skills),
    ]

    if not gap_specs:
        return CareerRecommendationReport(
            job_title=job.title,
            match_score=resolved_match.score.overall_score,
            matched_skills_evidence=matched_evidence,
            recommendations=[],
            summary=(
                f"Candidate matches all listed required and preferred skills for {job.title} "
                f"({resolved_match.score.overall_score}%)."
            ),
        )

    baseline_by_skill: dict[str, SkillRecommendation] = {
        skill: _build_deterministic_recommendation(skill, gap_type, job, related_experience)
        for skill, gap_type in gap_specs
    }

    if llm_client is None:
        ordered = [baseline_by_skill[skill] for skill, _ in gap_specs]
        summary = (
            f"Identified {len(resolved_match.missing_required_skills)} missing required skill(s) "
            f"and {len(resolved_match.missing_preferred_skills)} missing preferred skill(s) "
            f"for {job.title} (match score: {resolved_match.score.overall_score}%)."
        )
        return CareerRecommendationReport(
            job_title=job.title,
            match_score=resolved_match.score.overall_score,
            matched_skills_evidence=matched_evidence,
            recommendations=ordered,
            summary=summary,
        )

    prompt = _build_anonymized_prompt(
        candidate=candidate,
        job=job,
        missing_required=resolved_match.missing_required_skills,
        missing_preferred=resolved_match.missing_preferred_skills,
        related_experience=related_experience,
    )
    try:
        llm_batch = llm_client.generate_structured(
            prompt,
            _LLMRecommendationBatch,
            system_instruction=_RECOMMENDATION_SYSTEM_INSTRUCTION,
        )
    except LLMError as exc:
        raise RecommendationError(f"Failed to generate LLM recommendations: {exc}") from exc

    llm_by_skill = {item.target_skill.strip().lower(): item for item in llm_batch.recommendations}
    final_recommendations: list[SkillRecommendation] = []
    for skill, _ in gap_specs:
        base = baseline_by_skill[skill]
        llm_item = llm_by_skill.get(skill.lower())
        if llm_item is not None:
            final_recommendations.append(
                SkillRecommendation(
                    target_skill=base.target_skill,
                    gap_type=base.gap_type,
                    priority=base.priority,
                    reason=llm_item.reason.strip() or base.reason,
                    suggested_action=llm_item.suggested_action.strip() or base.suggested_action,
                    related_experience=base.related_experience,
                )
            )
        else:
            final_recommendations.append(base)

    return CareerRecommendationReport(
        job_title=job.title,
        match_score=resolved_match.score.overall_score,
        matched_skills_evidence=matched_evidence,
        recommendations=final_recommendations,
        summary=llm_batch.summary.strip() or f"Recommendations generated for {job.title}.",
    )
