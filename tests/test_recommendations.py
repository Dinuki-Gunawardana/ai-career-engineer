"""Unit tests for skill evidence extraction and career recommendations."""

from unittest.mock import MagicMock

import pytest

from app.llm import LLMRequestError
from app.recommendations import (
    RecommendationError,
    extract_skill_evidence,
    generate_recommendations,
)
from app.recommendations.recommender import _LLMRecommendationBatch, _LLMRecommendationItem
from app.schemas import (
    CandidateProfile,
    CertificationItem,
    EducationItem,
    JobRequirements,
    ProjectItem,
    WorkExperience,
)


def _sample_candidate() -> CandidateProfile:
    return CandidateProfile(
        full_name="Ada Lovelace",
        headline="Backend Python Engineer",
        location="London, UK",
        skills=["Python", "PostgreSQL"],
        experience=[
            WorkExperience(
                role="Software Engineer",
                company="Acme Corp",
                start_year=2022,
                is_current=True,
                description="Developed backend microservices.",
                highlights=["Optimized Postgres queries for reporting.", "Built REST APIs with FastAPI."],
                skills_used=["Python", "FastAPI"],
            )
        ],
        projects=[
            ProjectItem(
                name="CV Analyzer",
                description="Extracts skills using Python.",
                technologies=["Python", "Pydantic"],
                highlights=["Deployed with Docker containers."],
            )
        ],
        education=[
            EducationItem(
                degree="BSc",
                institution="State University",
                field_of_study="Machine Learning",
                graduation_year=2021,
            )
        ],
        certifications=[
            CertificationItem(name="AWS Certified Developer", issuer="AWS", year=2023)
        ],
    )


def test_extract_skill_evidence_distinguishes_explicit_and_inferred() -> None:
    """Extract explicit evidence from skill tags and inferred evidence from prose."""
    candidate = _sample_candidate()
    report = extract_skill_evidence(
        candidate,
        target_skills=["python", "postgresql", "docker", "machine learning", "kubernetes"],
    )

    assert set(report.supported_skills) == {"python", "postgresql", "docker", "machine learning"}
    assert report.unsupported_skills == ["kubernetes"]

    python_types = {item.evidence_type for item in report.evidence_by_skill["python"]}
    assert python_types == {"explicit", "inferred"}

    pg_items = report.evidence_by_skill["postgresql"]
    assert any(item.evidence_type == "explicit" and item.source_section == "skills" for item in pg_items)
    assert any(
        item.evidence_type == "inferred"
        and item.source_section == "experience"
        and "Postgres" in item.excerpt
        for item in pg_items
    )

    docker_items = report.evidence_by_skill["docker"]
    assert len(docker_items) == 1
    assert docker_items[0].evidence_type == "inferred"
    assert docker_items[0].source_section == "projects"

    ml_items = report.evidence_by_skill["machine learning"]
    assert len(ml_items) == 1
    assert ml_items[0].evidence_type == "inferred"
    assert ml_items[0].source_section == "education"


def test_extract_skill_evidence_from_certifications() -> None:
    """Detect explicit skill evidence in certification names."""
    candidate = _sample_candidate()
    report = extract_skill_evidence(candidate, target_skills=["aws"])

    assert report.supported_skills == ["aws"]
    assert report.evidence_by_skill["aws"][0].evidence_type == "explicit"
    assert report.evidence_by_skill["aws"][0].source_section == "certifications"


def test_generate_recommendations_deterministic_without_llm() -> None:
    """Generate gap-based recommendations connected to existing candidate experience."""
    candidate = _sample_candidate()
    job = JobRequirements(
        title="Senior Backend Engineer",
        required_skills=["Python", "PostgreSQL", "Kubernetes"],
        preferred_skills=["Terraform"],
    )

    report = generate_recommendations(candidate, job)

    assert report.job_title == "Senior Backend Engineer"
    assert report.match_score < 100.0
    assert len(report.matched_skills_evidence) > 0
    assert [rec.target_skill for rec in report.recommendations] == ["kubernetes", "terraform"]
    assert report.recommendations[0].gap_type == "required"
    assert report.recommendations[0].priority == "high"
    assert report.recommendations[1].gap_type == "preferred"
    assert report.recommendations[1].priority == "medium"
    assert any("Software Engineer @ Acme Corp" in rel for rel in report.recommendations[0].related_experience)


def test_generate_recommendations_full_match_skips_llm() -> None:
    """Return empty recommendations and avoid LLM calls when no skills are missing."""
    candidate = _sample_candidate()
    job = JobRequirements(
        title="Python Developer",
        required_skills=["Python", "FastAPI"],
        preferred_skills=["Pydantic"],
    )
    mock_llm = MagicMock()

    report = generate_recommendations(candidate, job, llm_client=mock_llm)

    assert report.match_score == 100.0
    assert report.recommendations == []
    mock_llm.generate_structured.assert_not_called()


def test_generate_recommendations_with_mocked_llm_anonymizes_pii() -> None:
    """Use mocked LLM for tailored recommendations without sending candidate PII."""
    candidate = _sample_candidate()
    job = JobRequirements(
        title="Platform Engineer",
        required_skills=["Python", "Kubernetes"],
        preferred_skills=["Terraform"],
        responsibilities=["Operate Kubernetes workloads"],
    )

    mock_llm = MagicMock()
    mock_llm.generate_structured.return_value = _LLMRecommendationBatch(
        recommendations=[
            _LLMRecommendationItem(
                target_skill="kubernetes",
                reason="Required for operating containerized production workloads.",
                suggested_action="Containerize your CV Analyzer project and deploy it to a local Kubernetes cluster.",
            ),
            _LLMRecommendationItem(
                target_skill="hallucinated-skill",
                reason="Should be ignored.",
                suggested_action="Should not appear.",
            ),
        ],
        summary="Strong Python foundation; focus on Kubernetes first, then Terraform.",
    )

    report = generate_recommendations(candidate, job, llm_client=mock_llm)

    sent_prompt = mock_llm.generate_structured.call_args.args[0]
    assert "Ada Lovelace" not in sent_prompt
    assert "London, UK" not in sent_prompt

    assert [rec.target_skill for rec in report.recommendations] == ["kubernetes", "terraform"]
    assert "CV Analyzer" in report.recommendations[0].suggested_action
    # 'terraform' was omitted by mock LLM so deterministic baseline is preserved
    assert report.recommendations[1].gap_type == "preferred"
    assert report.summary == "Strong Python foundation; focus on Kubernetes first, then Terraform."


def test_generate_recommendations_wraps_llm_errors() -> None:
    """Wrap LLM failures into RecommendationError."""
    candidate = _sample_candidate()
    job = JobRequirements(title="Platform Engineer", required_skills=["Kubernetes"])

    mock_llm = MagicMock()
    mock_llm.generate_structured.side_effect = LLMRequestError("Gemini API error (HTTP 503)")

    with pytest.raises(RecommendationError, match="HTTP 503"):
        generate_recommendations(candidate, job, llm_client=mock_llm)
