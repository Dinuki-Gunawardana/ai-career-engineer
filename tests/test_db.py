"""Isolated database, Alembic migration, and repository tests (no live Supabase required)."""

from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import inspect

from app.agent import InterviewSession
from app.db import (
    DatabaseConfig,
    DatabaseConfigurationError,
    RecordNotFoundError,
    build_connect_args,
    create_db_engine,
    create_session_factory,
    get_analysis,
    get_candidate,
    get_interview_session,
    get_job,
    list_candidates,
    list_jobs,
    load_database_config,
    normalize_database_url,
    save_analysis,
    save_candidate,
    save_interview_session,
    save_job,
    update_interview_session,
)
from app.matching import match_skills
from app.recommendations import generate_recommendations
from app.schemas import CandidateProfile, JobRequirements


def _migrate_temp_db(db_path: Path) -> str:
    url = f"sqlite:///{db_path.as_posix()}"
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(alembic_cfg, "head")
    return url


def test_database_config_hides_credentials_in_repr() -> None:
    """Ensure DB passwords never appear in config repr output."""
    cfg = DatabaseConfig(
        url="postgresql+psycopg://postgres:super-secret-pass@db.proj.supabase.co:5432/postgres"
    )
    assert "super-secret-pass" not in repr(cfg)


def test_normalize_database_url_and_supabase_connect_args() -> None:
    """Normalize postgres/postgresql URLs and configure SSL/pooler settings."""
    assert (
        normalize_database_url("postgres://user:pass@db.example.supabase.co:5432/postgres")
        == "postgresql+psycopg://user:pass@db.example.supabase.co:5432/postgres"
    )
    assert build_connect_args("postgresql+psycopg://u:p@db.proj.supabase.co:5432/postgres") == {
        "sslmode": "require"
    }
    assert build_connect_args("postgresql+psycopg://u:p@aws-0.pooler.supabase.com:6543/postgres") == {
        "sslmode": "require",
        "prepare_threshold": None,
    }
    assert build_connect_args("postgresql+psycopg://u:p@localhost:5432/postgres") == {}


def test_load_database_config_from_env_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Load DATABASE_URL and optional DATABASE_MIGRATION_URL from .env."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_MIGRATION_URL", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_URL=postgresql://u:p@pooler.supabase.com:6543/postgres\n"
        "DATABASE_MIGRATION_URL=postgresql://u:p@db.proj.supabase.co:5432/postgres\n",
        encoding="utf-8",
    )

    cfg = load_database_config(env_file=env_file)
    assert cfg.url.startswith("postgresql+psycopg://")
    assert ":6543/" in cfg.url
    assert ":5432/" in cfg.effective_migration_url


def test_load_database_config_missing_raises(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Raise DatabaseConfigurationError when DATABASE_URL is missing."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(DatabaseConfigurationError, match="DATABASE_URL"):
        load_database_config(env_file=empty_env)


def test_alembic_initial_migration_creates_expected_tables(tmp_path: Path) -> None:
    """Run Alembic upgrade head against an isolated DB and verify all tables exist."""
    url = _migrate_temp_db(tmp_path / "migrated.db")
    engine = create_db_engine(url)
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    assert {"candidates", "jobs", "analyses", "interview_sessions"}.issubset(tables)


def test_repositories_crud_round_trip(tmp_path: Path) -> None:
    """Persist and reload candidates, jobs, analyses, and interview sessions."""
    url = _migrate_temp_db(tmp_path / "repo.db")
    engine = create_db_engine(url)
    session_factory = create_session_factory(engine)

    candidate = CandidateProfile(full_name="Ada Lovelace", headline="AI Engineer", skills=["Python"])
    job = JobRequirements(
        title="Backend Engineer",
        company="TechCo",
        required_skills=["Python", "PostgreSQL"],
    )
    match_result = match_skills(candidate, job)
    recommendations = generate_recommendations(candidate, job, match_result)
    interview_session = InterviewSession(candidate=candidate, job=job, max_questions=3)

    with session_factory() as db:
        cand_rec = save_candidate(db, candidate, source_filename="ada_cv.pdf")
        job_rec = save_job(db, job)
        analysis_rec = save_analysis(
            db,
            candidate_id=cand_rec.id,
            job_id=job_rec.id,
            match_result=match_result,
            recommendations=recommendations,
        )
        sess_rec = save_interview_session(
            db,
            candidate_id=cand_rec.id,
            job_id=job_rec.id,
            interview_session=interview_session,
        )

        assert get_candidate(db, cand_rec.id).full_name == "Ada Lovelace"
        assert len(list_candidates(db)) == 1
        assert get_job(db, job_rec.id).title == "Backend Engineer"
        assert len(list_jobs(db)) == 1
        assert get_analysis(db, analysis_rec.id).overall_score == match_result.score.overall_score
        assert get_interview_session(db, sess_rec.id).status == "initialized"

        interview_session.complete()
        updated = update_interview_session(db, interview_session)
        assert updated.status == "completed"

        with pytest.raises(RecordNotFoundError):
            get_candidate(db, "missing-id")

    engine.dispose()
