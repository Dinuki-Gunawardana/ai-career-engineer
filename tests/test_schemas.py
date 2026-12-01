"""Unit tests for CandidateProfile and JobRequirements domain schemas."""

import pytest
from pydantic import ValidationError

from app.schemas import (
    CandidateProfile,
    CertificationItem,
    EducationItem,
    EducationRequirement,
    ExperienceRequirement,
    JobRequirements,
    ProjectItem,
    WorkExperience,
)


def test_candidate_profile_minimal_valid() -> None:
    """Create a minimal CandidateProfile with defaults for optional collections."""
    profile = CandidateProfile(full_name="  Ada Lovelace  ")

    assert profile.full_name == "Ada Lovelace"
    assert profile.skills == []
    assert profile.experience == []
    assert profile.education == []
    assert profile.projects == []
    assert profile.certifications == []
    assert profile.languages == []


def test_candidate_profile_full_valid() -> None:
    """Create a full CandidateProfile with nested experience, education, and projects."""
    profile = CandidateProfile(
        full_name="Jane Doe",
        headline="Backend Python Engineer",
        summary="5 years building APIs and data pipelines.",
        location="Remote",
        years_of_experience=5.0,
        skills=["Python", "Pydantic", "PostgreSQL"],
        experience=[
            WorkExperience(
                role="Software Engineer",
                company="Acme Corp",
                start_year=2021,
                is_current=True,
                highlights=["Built REST services with FastAPI."],
                skills_used=["Python", "FastAPI"],
            )
        ],
        education=[
            EducationItem(
                degree="BSc",
                institution="State University",
                field_of_study="Computer Science",
                graduation_year=2020,
            )
        ],
        projects=[
            ProjectItem(
                name="CV Analyzer",
                description="Extracts structured skills from resumes.",
                technologies=["Python", "Pydantic"],
                highlights=["95% schema validation accuracy."],
            )
        ],
        certifications=[
            CertificationItem(
                name="AWS Certified Developer",
                issuer="Amazon Web Services",
                year=2023,
            )
        ],
        languages=["English"],
    )

    assert profile.experience[0].is_current is True
    assert profile.experience[0].end_year is None
    assert profile.education[0].graduation_year == 2020
    assert profile.projects[0].technologies == ["Python", "Pydantic"]
    assert profile.certifications[0].year == 2023


@pytest.mark.parametrize("bad_name", ["", "   "])
def test_candidate_profile_rejects_blank_name(bad_name: str) -> None:
    """Reject empty or whitespace-only full_name."""
    with pytest.raises(ValidationError):
        CandidateProfile(full_name=bad_name)


def test_candidate_profile_rejects_negative_experience_years() -> None:
    """Reject negative years_of_experience."""
    with pytest.raises(ValidationError):
        CandidateProfile(full_name="Jane Doe", years_of_experience=-1.0)


def test_candidate_profile_rejects_blank_skill() -> None:
    """Reject blank entries in skills list."""
    with pytest.raises(ValidationError):
        CandidateProfile(full_name="Jane Doe", skills=["Python", "   "])


def test_work_experience_rejects_end_year_before_start_year() -> None:
    """Reject WorkExperience when end_year is earlier than start_year."""
    with pytest.raises(ValidationError, match="end_year must be greater than or equal to start_year"):
        WorkExperience(
            role="Engineer",
            company="Acme",
            start_year=2023,
            end_year=2021,
        )


def test_work_experience_rejects_current_role_with_end_year() -> None:
    """Reject WorkExperience when is_current is True and end_year is provided."""
    with pytest.raises(ValidationError, match="end_year must be None when is_current is True"):
        WorkExperience(
            role="Engineer",
            company="Acme",
            start_year=2022,
            end_year=2024,
            is_current=True,
        )


def test_work_experience_rejects_out_of_range_year() -> None:
    """Reject implausible start_year values."""
    with pytest.raises(ValidationError):
        WorkExperience(role="Engineer", company="Acme", start_year=1800)


def test_candidate_profile_rejects_extra_fields() -> None:
    """Reject unexpected fields on domain models."""
    with pytest.raises(ValidationError):
        CandidateProfile(full_name="Jane Doe", unknown_field="unexpected")  # type: ignore[call-arg]


def test_job_requirements_minimal_valid() -> None:
    """Create minimal JobRequirements with defaults."""
    job = JobRequirements(title="  AI Engineer  ")

    assert job.title == "AI Engineer"
    assert job.required_skills == []
    assert job.preferred_skills == []
    assert job.experience is None
    assert job.education is None
    assert job.responsibilities == []
    assert job.languages == []


def test_job_requirements_full_valid() -> None:
    """Create full JobRequirements with nested experience and education models."""
    job = JobRequirements(
        title="Senior Python Engineer",
        company="TechCo",
        location="Hybrid",
        summary="Build backend services and AI workflows.",
        required_skills=["Python", "PostgreSQL"],
        preferred_skills=["Docker", "FastAPI"],
        experience=ExperienceRequirement(min_years=3, max_years=6, level="senior"),
        education=EducationRequirement(
            minimum_degree="Bachelor's",
            preferred_fields=["Computer Science", "Engineering"],
            is_required=True,
        ),
        responsibilities=["Design APIs", "Write unit tests"],
        languages=["English"],
    )

    assert job.experience is not None
    assert job.experience.level == "senior"
    assert job.education is not None
    assert job.education.is_required is True


@pytest.mark.parametrize("bad_title", ["", "   "])
def test_job_requirements_rejects_blank_title(bad_title: str) -> None:
    """Reject empty or whitespace-only job title."""
    with pytest.raises(ValidationError):
        JobRequirements(title=bad_title)


def test_experience_requirement_rejects_inverted_year_range() -> None:
    """Reject ExperienceRequirement when max_years < min_years."""
    with pytest.raises(ValidationError, match="max_years must be greater than or equal to min_years"):
        ExperienceRequirement(min_years=5, max_years=2)


def test_experience_requirement_rejects_invalid_level() -> None:
    """Reject unsupported seniority level values."""
    with pytest.raises(ValidationError):
        ExperienceRequirement(level="wizard")  # type: ignore[arg-type]


def test_job_requirements_rejects_extra_fields() -> None:
    """Reject unexpected fields on JobRequirements."""
    with pytest.raises(ValidationError):
        JobRequirements(title="AI Engineer", salary_band="100k")  # type: ignore[call-arg]
