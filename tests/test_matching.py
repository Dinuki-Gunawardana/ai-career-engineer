"""Unit tests for deterministic skill normalization and matching."""

import pytest

from app.matching import (
    collect_candidate_skills,
    match_skill_lists,
    match_skills,
    normalize_skill,
    normalize_skills,
)
from app.schemas import (
    CandidateProfile,
    JobRequirements,
    ProjectItem,
    WorkExperience,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  Python  ", "python"),
        ("PyThOn 3", "python"),
        ("Postgres", "postgresql"),
        ("K8s", "kubernetes"),
        ("React.js", "react"),
        ("CI   CD", "ci/cd"),
        ("Large Language Models", "llm"),
        ("scikit learn", "scikit-learn"),
        ("   ", ""),
    ],
)
def test_normalize_skill_cases_whitespace_and_aliases(raw: str, expected: str) -> None:
    """Normalize casing, whitespace, and built-in aliases."""
    assert normalize_skill(raw) == expected


def test_normalize_skill_custom_aliases() -> None:
    """Apply caller-provided custom aliases on top of normalization."""
    assert normalize_skill("PyTorch Lightning", custom_aliases={"pytorch lightning": "lightning"}) == "lightning"


def test_normalize_skills_deduplicates_preserving_order() -> None:
    """Deduplicate normalized skills while keeping first-seen order."""
    raw = ["Python", "py", "  Postgres ", "PostgreSQL", "", "Docker"]
    assert normalize_skills(raw) == ["python", "postgresql", "docker"]


def test_collect_candidate_skills_across_profile_sections() -> None:
    """Aggregate skills from top-level skills, work experience, and projects."""
    profile = CandidateProfile(
        full_name="Ada Lovelace",
        skills=["Python", "Postgres"],
        experience=[
            WorkExperience(
                role="Backend Engineer",
                company="Acme",
                skills_used=["Fast API", "Docker"],
            )
        ],
        projects=[
            ProjectItem(
                name="ML Pipeline",
                technologies=["sklearn", "PostgreSQL"],
            )
        ],
    )

    assert collect_candidate_skills(profile) == [
        "python",
        "postgresql",
        "fastapi",
        "docker",
        "scikit-learn",
    ]


def test_match_skills_partial_match_and_weighted_score() -> None:
    """Compute matched/missing/additional skills and weighted overall score."""
    candidate = CandidateProfile(
        full_name="Jane Doe",
        skills=["Python", "Postgres", "Git"],
        projects=[ProjectItem(name="API", technologies=["Fast API"])],
    )
    job = JobRequirements(
        title="Backend Engineer",
        required_skills=["Python", "PostgreSQL", "Docker", "Kubernetes"],
        preferred_skills=["FastAPI", "Terraform"],
    )

    result = match_skills(candidate, job)

    assert result.matched_required_skills == ["python", "postgresql"]
    assert result.missing_required_skills == ["docker", "kubernetes"]
    assert result.matched_preferred_skills == ["fastapi"]
    assert result.missing_preferred_skills == ["terraform"]
    assert result.matched_skills == ["python", "postgresql", "fastapi"]
    assert result.additional_candidate_skills == ["git"]

    # 2/4 required = 50.0%, 1/2 preferred = 50.0% -> 0.8*50 + 0.2*50 = 50.0%
    assert result.score.required_score == 50.0
    assert result.score.preferred_score == 50.0
    assert result.score.overall_score == 50.0
    assert "2/4 required skills" in result.score.explanation
    assert "1/2 preferred skills" in result.score.explanation


def test_match_skills_full_match() -> None:
    """Score 100.0% when all required and preferred skills match."""
    result = match_skill_lists(
        candidate_skills=["py", "k8s", "ts"],
        required_skills=["Python", "Kubernetes"],
        preferred_skills=["TypeScript"],
    )

    assert result.missing_required_skills == []
    assert result.missing_preferred_skills == []
    assert result.score.overall_score == 100.0


def test_match_skills_zero_match() -> None:
    """Score 0.0% when no candidate skills match any requirement."""
    result = match_skill_lists(
        candidate_skills=["Java", "Spring"],
        required_skills=["Python", "Docker"],
        preferred_skills=["Terraform"],
    )

    assert result.matched_skills == []
    assert result.missing_required_skills == ["python", "docker"]
    assert result.missing_preferred_skills == ["terraform"]
    assert result.additional_candidate_skills == ["java", "spring"]
    assert result.score.overall_score == 0.0


def test_match_skills_deduplicates_required_from_preferred() -> None:
    """Do not double-count a skill listed in both required and preferred."""
    result = match_skill_lists(
        candidate_skills=["Python"],
        required_skills=["Python", "SQL"],
        preferred_skills=["py", "Docker"],
    )

    assert result.normalized_required_skills == ["python", "sql"]
    assert result.normalized_preferred_skills == ["docker"]
    assert result.matched_required_skills == ["python"]
    assert result.matched_preferred_skills == []


def test_match_skills_only_required_specified() -> None:
    """Use 100% of weight on required_skills when preferred_skills is empty."""
    result = match_skill_lists(
        candidate_skills=["Python"],
        required_skills=["Python", "Docker"],
        preferred_skills=[],
    )

    assert result.score.required_score == 50.0
    assert result.score.preferred_score == 100.0
    assert result.score.overall_score == 50.0


def test_match_skills_only_preferred_specified() -> None:
    """Use 100% of weight on preferred_skills when required_skills is empty."""
    result = match_skill_lists(
        candidate_skills=["Docker"],
        required_skills=[],
        preferred_skills=["Docker", "Terraform"],
    )

    assert result.score.required_score == 100.0
    assert result.score.preferred_score == 50.0
    assert result.score.overall_score == 50.0


def test_match_skills_no_job_skills_specified() -> None:
    """Default to 100.0% when neither required nor preferred skills are specified."""
    result = match_skill_lists(candidate_skills=["Python"], required_skills=[], preferred_skills=[])

    assert result.score.overall_score == 100.0
    assert result.additional_candidate_skills == ["python"]


def test_match_skills_empty_candidate_skills() -> None:
    """Score 0.0% when candidate has no skills and job has requirements."""
    result = match_skill_lists(
        candidate_skills=[],
        required_skills=["Python"],
        preferred_skills=["Docker"],
    )

    assert result.score.overall_score == 0.0
    assert result.missing_required_skills == ["python"]
    assert result.missing_preferred_skills == ["docker"]


def test_match_skills_invalid_weights_raise() -> None:
    """Reject negative weights or weights that do not sum to 1.0."""
    with pytest.raises(ValueError, match="non-negative"):
        match_skill_lists(["Python"], ["Python"], required_weight=-0.2, preferred_weight=1.2)

    with pytest.raises(ValueError, match="sum to 1.0"):
        match_skill_lists(["Python"], ["Python"], required_weight=0.6, preferred_weight=0.6)
