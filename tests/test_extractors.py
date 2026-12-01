"""Mocked unit tests for Gemini structured output and CV/job extractors."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.extractors import (
    ExtractionError,
    extract_candidate_profile,
    extract_candidate_profile_from_file,
    extract_job_requirements,
    extract_job_requirements_from_file,
)
from app.llm import (
    GeminiClient,
    GeminiConfig,
    LLMRequestError,
    LLMResponseValidationError,
)
from app.schemas import CandidateProfile, JobRequirements


def _make_gemini_client(output_text: str) -> tuple[GeminiClient, MagicMock]:
    mock_sdk = MagicMock()
    mock_sdk.interactions.create.return_value = SimpleNamespace(output_text=output_text)
    cfg = GeminiConfig(api_key="dummy-key", model="gemini-3.8-flash")
    return GeminiClient(cfg, sdk_client=mock_sdk), mock_sdk


def test_gemini_generate_structured_valid_json() -> None:
    """Validate structured JSON output against CandidateProfile schema."""
    payload = {
        "full_name": "Ada Lovelace",
        "headline": "Mathematician",
        "skills": ["Python", "SQL"],
    }
    client, mock_sdk = _make_gemini_client(json.dumps(payload))

    result = client.generate_structured(
        "Extract profile",
        CandidateProfile,
        system_instruction="Be precise.",
    )

    assert isinstance(result, CandidateProfile)
    assert result.full_name == "Ada Lovelace"
    assert result.skills == ["Python", "SQL"]
    mock_sdk.interactions.create.assert_called_once_with(
        model="gemini-3.8-flash",
        input="Extract profile",
        response_format=CandidateProfile.model_json_schema(),
        store=False,
        system_instruction="Be precise.",
    )


def test_gemini_generate_structured_empty_output_raises() -> None:
    """Raise LLMResponseValidationError when model returns empty output."""
    client, _ = _make_gemini_client("   ")

    with pytest.raises(LLMResponseValidationError, match="empty response"):
        client.generate_structured("Extract profile", CandidateProfile)


def test_gemini_generate_structured_malformed_json_raises() -> None:
    """Raise LLMResponseValidationError when model returns invalid JSON."""
    client, _ = _make_gemini_client("{not valid json")

    with pytest.raises(LLMResponseValidationError, match="failed CandidateProfile validation"):
        client.generate_structured("Extract profile", CandidateProfile)


def test_extract_candidate_profile_incomplete_cv() -> None:
    """Preserve None/empty defaults when CV omits optional information."""
    payload = {"full_name": "Jane Doe"}
    client, _ = _make_gemini_client(json.dumps(payload))

    profile = extract_candidate_profile("Jane Doe\nSoftware Developer", client)

    assert profile.full_name == "Jane Doe"
    assert profile.headline is None
    assert profile.years_of_experience is None
    assert profile.skills == []
    assert profile.experience == []
    assert profile.education == []


def test_extract_candidate_profile_from_file(tmp_path: Path) -> None:
    """Parse CV file via document parser and extract validated CandidateProfile."""
    cv_file = tmp_path / "cv.txt"
    cv_file.write_text("John Smith\nSkills: Python, FastAPI", encoding="utf-8")

    payload = {
        "full_name": "John Smith",
        "skills": ["Python", "FastAPI"],
    }
    client, _ = _make_gemini_client(json.dumps(payload))

    profile = extract_candidate_profile_from_file(cv_file, client)

    assert profile.full_name == "John Smith"
    assert profile.skills == ["Python", "FastAPI"]


def test_extract_job_requirements_incomplete_jd() -> None:
    """Preserve None/empty defaults when job description omits optional details."""
    payload = {
        "title": "Backend Engineer",
        "required_skills": ["Python"],
    }
    client, _ = _make_gemini_client(json.dumps(payload))

    job = extract_job_requirements("Hiring Backend Engineer with Python.", client)

    assert job.title == "Backend Engineer"
    assert job.required_skills == ["Python"]
    assert job.preferred_skills == []
    assert job.experience is None
    assert job.education is None


def test_extract_job_requirements_from_file(tmp_path: Path) -> None:
    """Parse job description file and extract validated JobRequirements."""
    jd_file = tmp_path / "jd.txt"
    jd_file.write_text("Senior AI Engineer\nRequired: Python, Pydantic", encoding="utf-8")

    payload = {
        "title": "Senior AI Engineer",
        "required_skills": ["Python", "Pydantic"],
        "experience": {"min_years": 4, "level": "senior"},
    }
    client, _ = _make_gemini_client(json.dumps(payload))

    job = extract_job_requirements_from_file(jd_file, client)

    assert job.title == "Senior AI Engineer"
    assert job.experience is not None
    assert job.experience.min_years == 4
    assert job.experience.level == "senior"


def test_extract_candidate_profile_rejects_invalid_schema_response() -> None:
    """Raise ExtractionError when LLM returns data violating Pydantic constraints."""
    bad_payload = {
        "full_name": "Jane Doe",
        "experience": [
            {
                "role": "Engineer",
                "company": "Acme",
                "start_year": 2024,
                "end_year": 2020,
            }
        ],
    }
    client, _ = _make_gemini_client(json.dumps(bad_payload))

    with pytest.raises(ExtractionError, match="Failed to extract candidate profile"):
        extract_candidate_profile("Jane Doe worked at Acme.", client)


def test_extract_job_requirements_rejects_extra_fields() -> None:
    """Raise ExtractionError when LLM returns unexpected extra fields."""
    bad_payload = {
        "title": "AI Engineer",
        "invented_field": "not allowed",
    }
    client, _ = _make_gemini_client(json.dumps(bad_payload))

    with pytest.raises(ExtractionError, match="Failed to extract job requirements"):
        extract_job_requirements("AI Engineer role.", client)


def test_extract_empty_text_raises_extraction_error() -> None:
    """Raise ExtractionError on empty text without calling the LLM."""
    mock_client = MagicMock()

    with pytest.raises(ExtractionError, match="Failed to extract candidate profile"):
        extract_candidate_profile("   \n  ", mock_client)

    with pytest.raises(ExtractionError, match="Failed to extract job requirements"):
        extract_job_requirements("   \n  ", mock_client)

    mock_client.generate_structured.assert_not_called()


def test_extract_missing_file_raises_extraction_error(tmp_path: Path) -> None:
    """Raise ExtractionError when input file does not exist."""
    mock_client = MagicMock()
    missing = tmp_path / "missing.pdf"

    with pytest.raises(ExtractionError, match="Document not found"):
        extract_candidate_profile_from_file(missing, mock_client)

    with pytest.raises(ExtractionError, match="Document not found"):
        extract_job_requirements_from_file(missing, mock_client)


def test_extract_propagates_llm_api_errors_as_extraction_error() -> None:
    """Wrap LLM provider failures cleanly in ExtractionError."""
    mock_client = MagicMock()
    mock_client.generate_structured.side_effect = LLMRequestError(
        "Gemini API error (HTTP 503): InternalServerError"
    )

    with pytest.raises(ExtractionError, match="HTTP 503"):
        extract_candidate_profile("Jane Doe, Python developer", mock_client)
