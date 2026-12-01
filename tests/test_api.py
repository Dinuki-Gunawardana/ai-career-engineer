"""API integration tests using FastAPI TestClient, isolated DB, and mocked LLM."""

from collections.abc import Generator
from pathlib import Path
from unittest.mock import MagicMock

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app.agent import AnswerEvaluation
from app.agent.interview_agent import (
    _GeneratedQuestionPayload,
    _PlannedToolCall,
    _ToolSelectionPlan,
)
from app.api.dependencies import get_db, get_llm_client, get_optional_llm_client
from app.api.main import create_app
from app.db import create_db_engine, create_session_factory
from app.llm import (
    LLMConfigurationError,
    LLMServiceUnavailableError,
    LLMTimeoutError,
)
from app.recommendations.recommender import _LLMRecommendationBatch, _LLMRecommendationItem
from app.schemas import CandidateProfile, JobRequirements


def _make_test_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mock_llm: MagicMock | None = None,
) -> tuple[TestClient, object]:
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "")

    db_path = tmp_path / "api_test.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(db_url)
    session_factory = create_session_factory(engine)

    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_db
    if mock_llm is not None:
        app.dependency_overrides[get_llm_client] = lambda: mock_llm
        app.dependency_overrides[get_optional_llm_client] = lambda: mock_llm

    return TestClient(app), engine


def test_health_endpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Return status ok on GET /api/health."""
    client, engine = _make_test_client(tmp_path, monkeypatch)
    try:
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"
    finally:
        engine.dispose()


def test_candidate_upload_text_and_retrieval(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Upload CV file, paste CV text, list, and retrieve candidates."""
    mock_llm = MagicMock()
    mock_llm.generate_structured.return_value = CandidateProfile(
        full_name="Jane Doe",
        headline="Backend Engineer",
        skills=["Python", "PostgreSQL"],
    )

    client, engine = _make_test_client(tmp_path, monkeypatch, mock_llm)
    try:
        upload_res = client.post(
            "/api/candidates/upload",
            files={"file": ("jane_cv.txt", b"Jane Doe\nPython, PostgreSQL", "text/plain")},
        )
        assert upload_res.status_code == 201
        created = upload_res.json()
        assert created["source_filename"] == "jane_cv.txt"
        assert created["profile"]["full_name"] == "Jane Doe"

        text_res = client.post(
            "/api/candidates/text",
            json={"cv_text": "Jane Doe\nPython developer"},
        )
        assert text_res.status_code == 201

        list_res = client.get("/api/candidates")
        assert list_res.status_code == 200
        assert len(list_res.json()) == 2

        get_res = client.get(f"/api/candidates/{created['id']}")
        assert get_res.status_code == 200
        assert get_res.json()["id"] == created["id"]

        missing_res = client.get("/api/candidates/nonexistent")
        assert missing_res.status_code == 404
    finally:
        engine.dispose()


def test_candidate_upload_validation_and_missing_llm(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reject unsupported extensions, oversized files (>5 MB), and missing LLM config."""
    client, engine = _make_test_client(tmp_path, monkeypatch, mock_llm=None)
    try:
        # Missing Gemini credentials -> 503
        res_503 = client.post(
            "/api/candidates/text",
            json={"cv_text": "Jane Doe\nPython"},
        )
        assert res_503.status_code == 503

        # Override LLM for file validation checks
        client.app.dependency_overrides[get_llm_client] = lambda: MagicMock()  # type: ignore[union-attr]

        bad_ext = client.post(
            "/api/candidates/upload",
            files={"file": ("data.csv", b"a,b\n1,2", "text/csv")},
        )
        assert bad_ext.status_code == 400

        oversized = client.post(
            "/api/candidates/upload",
            files={"file": ("huge.txt", b"x" * (5 * 1024 * 1024 + 1), "text/plain")},
        )
        assert oversized.status_code == 413
    finally:
        engine.dispose()


def test_jobs_and_analyses_flow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create candidate + job, run deterministic and LLM analyses, and retrieve results."""
    mock_llm = MagicMock()
    mock_llm.generate_structured.side_effect = [
        CandidateProfile(full_name="Ada Lovelace", skills=["Python", "PostgreSQL"]),
        JobRequirements(
            title="Senior Backend Engineer",
            required_skills=["Python", "PostgreSQL", "Docker"],
            preferred_skills=["FastAPI"],
        ),
        _LLMRecommendationBatch(
            recommendations=[
                _LLMRecommendationItem(
                    target_skill="docker",
                    reason="Required for containerizing services.",
                    suggested_action="Containerize a FastAPI app with a multi-stage Dockerfile.",
                )
            ],
            summary="Focus on Docker next.",
        ),
    ]

    client, engine = _make_test_client(tmp_path, monkeypatch, mock_llm)
    try:
        cand = client.post("/api/candidates/text", json={"cv_text": "Ada Lovelace CV"}).json()
        job = client.post("/api/jobs", json={"job_text": "Senior Backend Engineer JD"}).json()

        # Structured job creation without LLM also works
        struct_job = client.post(
            "/api/jobs",
            json={"requirements": {"title": "AI Engineer", "required_skills": ["Python"]}},
        )
        assert struct_job.status_code == 201
        assert len(client.get("/api/jobs").json()) == 2
        assert client.get(f"/api/jobs/{job['id']}").status_code == 200

        # Deterministic analysis
        det_res = client.post(
            "/api/analyses",
            json={"candidate_id": cand["id"], "job_id": job["id"], "use_llm_recommendations": False},
        )
        assert det_res.status_code == 201
        det_body = det_res.json()
        assert det_body["match_result"]["missing_required_skills"] == ["docker"]

        # LLM-enhanced analysis
        llm_res = client.post(
            "/api/analyses",
            json={"candidate_id": cand["id"], "job_id": job["id"], "use_llm_recommendations": True},
        )
        assert llm_res.status_code == 201
        assert llm_res.json()["recommendations"]["summary"] == "Focus on Docker next."

        fetched = client.get(f"/api/analyses/{det_body['id']}")
        assert fetched.status_code == 200
    finally:
        engine.dispose()


def test_interview_session_endpoints_and_conflict_handling(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run full interview lifecycle through API endpoints and check 409 state errors."""
    mock_llm = MagicMock()
    mock_llm.generate_structured.side_effect = [
        CandidateProfile(full_name="Jane Doe", skills=["Python"]),
        _ToolSelectionPlan(tool_calls=[_PlannedToolCall(tool_name="match_candidate_skills", arguments={})]),
        _GeneratedQuestionPayload(
            question="How do you structure a Dockerfile for Python?",
            category="practical",
            target_skill="docker",
            rationale="Docker is a missing required skill.",
        ),
        AnswerEvaluation(
            relevance="high",
            technical_accuracy="strong",
            clarity="clear",
            depth="moderate",
            evidence_observed=["Explained multi-stage builds."],
            subjective_feedback="Clear practical answer.",
            improvement_suggestions=["Mention .dockerignore."],
        ),
    ]

    client, engine = _make_test_client(tmp_path, monkeypatch, mock_llm)
    try:
        cand = client.post("/api/candidates/text", json={"cv_text": "Jane Doe CV"}).json()
        job = client.post(
            "/api/jobs",
            json={"requirements": {"title": "Backend Engineer", "required_skills": ["Python", "Docker"]}},
        ).json()

        sess_res = client.post(
            "/api/interviews",
            json={"candidate_id": cand["id"], "job_id": job["id"], "max_questions": 2},
        )
        assert sess_res.status_code == 201
        session_id = sess_res.json()["id"]

        # Answering before a question is asked -> 409 Conflict
        early_ans = client.post(f"/api/interviews/{session_id}/answer", json={"answer": "Test"})
        assert early_ans.status_code == 409

        q_res = client.post(f"/api/interviews/{session_id}/next-question")
        assert q_res.status_code == 200
        assert q_res.json()["target_skill"] == "docker"

        a_res = client.post(
            f"/api/interviews/{session_id}/answer",
            json={"answer": "Use a multi-stage Dockerfile."},
        )
        assert a_res.status_code == 200
        assert a_res.json()["relevance"] == "high"

        finish_res = client.post(f"/api/interviews/{session_id}/finish")
        assert finish_res.status_code == 200
        assert finish_res.json()["session"]["status"] == "completed"

        get_res = client.get(f"/api/interviews/{session_id}")
        assert get_res.status_code == 200
        assert len(get_res.json()["session"]["turns"]) == 1
    finally:
        engine.dispose()


def test_missing_llm_config_raises_503_via_handler(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ensure LLMConfigurationError maps to HTTP 503."""
    client, engine = _make_test_client(tmp_path, monkeypatch)

    def _raise_missing_llm() -> None:
        raise LLMConfigurationError("Missing required Gemini configuration: GEMINI_API_KEY.")

    client.app.dependency_overrides[get_llm_client] = _raise_missing_llm  # type: ignore[union-attr]
    try:
        res = client.post("/api/candidates/text", json={"cv_text": "Jane Doe CV"})
        assert res.status_code == 503
        assert "GEMINI_API_KEY" in res.json()["detail"]
    finally:
        engine.dispose()


def test_candidate_text_maps_gemini_unavailable_and_timeout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Map upstream Gemini 503 and timeout errors to HTTP 503 and 504."""
    mock_llm = MagicMock()
    client, engine = _make_test_client(tmp_path, monkeypatch, mock_llm)
    try:
        mock_llm.generate_structured.side_effect = LLMServiceUnavailableError(
            "Gemini service is temporarily unavailable (HTTP 503)."
        )
        res_503 = client.post("/api/candidates/text", json={"cv_text": "Jane Doe CV"})
        assert res_503.status_code == 503
        assert "temporarily unavailable" in res_503.json()["detail"]

        mock_llm.generate_structured.side_effect = LLMTimeoutError(
            "Gemini request timed out."
        )
        res_504 = client.post("/api/candidates/text", json={"cv_text": "Jane Doe CV"})
        assert res_504.status_code == 504
        assert "timed out" in res_504.json()["detail"]
    finally:
        engine.dispose()
