"""Repository functions for persisting and loading domain models."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent import InterviewSession
from app.db.exceptions import RecordNotFoundError
from app.db.models import (
    AnalysisRecord,
    CandidateRecord,
    InterviewSessionRecord,
    JobRecord,
)
from app.matching import SkillMatchResult
from app.recommendations import CareerRecommendationReport
from app.schemas import CandidateProfile, JobRequirements


def save_candidate(
    session: Session,
    profile: CandidateProfile,
    *,
    source_filename: str | None = None,
) -> CandidateRecord:
    """Persist a CandidateProfile and return the created ORM record."""
    record = CandidateRecord(
        full_name=profile.full_name,
        headline=profile.headline,
        source_filename=source_filename,
        profile_json=profile.model_dump(mode="json"),
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def get_candidate(session: Session, candidate_id: str) -> CandidateRecord:
    """Retrieve a CandidateRecord by ID or raise RecordNotFoundError."""
    record = session.get(CandidateRecord, candidate_id)
    if record is None:
        raise RecordNotFoundError(f"Candidate '{candidate_id}' not found.")
    return record


def list_candidates(session: Session, *, limit: int = 50) -> list[CandidateRecord]:
    """Return recent CandidateRecord entries ordered newest first."""
    stmt = select(CandidateRecord).order_by(CandidateRecord.created_at.desc()).limit(limit)
    return list(session.scalars(stmt).all())


def save_job(session: Session, requirements: JobRequirements) -> JobRecord:
    """Persist JobRequirements and return the created ORM record."""
    record = JobRecord(
        title=requirements.title,
        company=requirements.company,
        requirements_json=requirements.model_dump(mode="json"),
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def get_job(session: Session, job_id: str) -> JobRecord:
    """Retrieve a JobRecord by ID or raise RecordNotFoundError."""
    record = session.get(JobRecord, job_id)
    if record is None:
        raise RecordNotFoundError(f"Job '{job_id}' not found.")
    return record


def list_jobs(session: Session, *, limit: int = 50) -> list[JobRecord]:
    """Return recent JobRecord entries ordered newest first."""
    stmt = select(JobRecord).order_by(JobRecord.created_at.desc()).limit(limit)
    return list(session.scalars(stmt).all())


def save_analysis(
    session: Session,
    *,
    candidate_id: str,
    job_id: str,
    match_result: SkillMatchResult,
    recommendations: CareerRecommendationReport,
) -> AnalysisRecord:
    """Persist match and recommendation results for a candidate-job pair."""
    get_candidate(session, candidate_id)
    get_job(session, job_id)
    record = AnalysisRecord(
        candidate_id=candidate_id,
        job_id=job_id,
        overall_score=match_result.score.overall_score,
        match_result_json=match_result.model_dump(mode="json"),
        recommendations_json=recommendations.model_dump(mode="json"),
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def get_analysis(session: Session, analysis_id: str) -> AnalysisRecord:
    """Retrieve an AnalysisRecord by ID or raise RecordNotFoundError."""
    record = session.get(AnalysisRecord, analysis_id)
    if record is None:
        raise RecordNotFoundError(f"Analysis '{analysis_id}' not found.")
    return record


def save_interview_session(
    session: Session,
    *,
    candidate_id: str,
    job_id: str,
    interview_session: InterviewSession,
) -> InterviewSessionRecord:
    """Persist a new InterviewSession."""
    get_candidate(session, candidate_id)
    get_job(session, job_id)
    record = InterviewSessionRecord(
        id=interview_session.session_id,
        candidate_id=candidate_id,
        job_id=job_id,
        status=interview_session.status,
        max_questions=interview_session.max_questions,
        session_json=interview_session.model_dump(mode="json"),
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def get_interview_session(
    session: Session,
    session_id: str,
) -> InterviewSessionRecord:
    """Retrieve an InterviewSessionRecord by ID or raise RecordNotFoundError."""
    record = session.get(InterviewSessionRecord, session_id)
    if record is None:
        raise RecordNotFoundError(f"Interview session '{session_id}' not found.")
    return record


def update_interview_session(
    session: Session,
    interview_session: InterviewSession,
) -> InterviewSessionRecord:
    """Update an existing persisted InterviewSessionRecord."""
    record = get_interview_session(session, interview_session.session_id)
    record.status = interview_session.status
    record.session_json = interview_session.model_dump(mode="json")
    session.commit()
    session.refresh(record)
    return record
