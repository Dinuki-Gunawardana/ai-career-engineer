"""Interactive interview session endpoints backed by InterviewAgent."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.agent import (
    AnswerEvaluation,
    InterviewAgent,
    InterviewQuestion,
    InterviewSession,
)
from app.api.dependencies import get_db, get_interview_agent
from app.api.schemas import (
    InterviewAnswerRequest,
    InterviewCreateRequest,
    InterviewSessionResponse,
)
from app.db import (
    get_candidate,
    get_interview_session,
    get_job,
    save_interview_session,
    update_interview_session,
)
from app.schemas import CandidateProfile, JobRequirements

router = APIRouter(prefix="/api/interviews", tags=["Interviews"])


def _to_session_response(record: object) -> InterviewSessionResponse:
    return InterviewSessionResponse(
        id=record.id,  # type: ignore[attr-defined]
        candidate_id=record.candidate_id,  # type: ignore[attr-defined]
        job_id=record.job_id,  # type: ignore[attr-defined]
        created_at=record.created_at,  # type: ignore[attr-defined]
        updated_at=record.updated_at,  # type: ignore[attr-defined]
        session=InterviewSession.model_validate(record.session_json),  # type: ignore[attr-defined]
    )


@router.post(
    "",
    response_model=InterviewSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_interview(
    body: InterviewCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[InterviewAgent, Depends(get_interview_agent)],
) -> InterviewSessionResponse:
    """Create and persist a new interview session for a candidate and job."""
    candidate_rec = get_candidate(db, body.candidate_id)
    job_rec = get_job(db, body.job_id)

    candidate = CandidateProfile.model_validate(candidate_rec.profile_json)
    job = JobRequirements.model_validate(job_rec.requirements_json)

    interview_session = agent.create_session(
        candidate,
        job,
        max_questions=body.max_questions,
    )
    record = save_interview_session(
        db,
        candidate_id=candidate_rec.id,
        job_id=job_rec.id,
        interview_session=interview_session,
    )
    return _to_session_response(record)


@router.post("/{session_id}/next-question", response_model=InterviewQuestion)
def request_next_question(
    session_id: str,
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[InterviewAgent, Depends(get_interview_agent)],
) -> InterviewQuestion:
    """Generate the next tailored interview question and persist updated session state."""
    record = get_interview_session(db, session_id)
    interview_session = InterviewSession.model_validate(record.session_json)

    question = agent.next_question(interview_session)
    update_interview_session(db, interview_session)
    return question


@router.post("/{session_id}/answer", response_model=AnswerEvaluation)
def submit_interview_answer(
    session_id: str,
    body: InterviewAnswerRequest,
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[InterviewAgent, Depends(get_interview_agent)],
) -> AnswerEvaluation:
    """Submit and evaluate an answer to the current pending interview question."""
    record = get_interview_session(db, session_id)
    interview_session = InterviewSession.model_validate(record.session_json)

    evaluation = agent.submit_answer(interview_session, body.answer)
    update_interview_session(db, interview_session)
    return evaluation


@router.post("/{session_id}/finish", response_model=InterviewSessionResponse)
def finish_interview(
    session_id: str,
    db: Annotated[Session, Depends(get_db)],
    agent: Annotated[InterviewAgent, Depends(get_interview_agent)],
) -> InterviewSessionResponse:
    """Mark an interview session as completed and persist the final state."""
    record = get_interview_session(db, session_id)
    interview_session = InterviewSession.model_validate(record.session_json)

    agent.finish_session(interview_session)
    updated = update_interview_session(db, interview_session)
    return _to_session_response(updated)


@router.get("/{session_id}", response_model=InterviewSessionResponse)
def get_interview(
    session_id: str,
    db: Annotated[Session, Depends(get_db)],
) -> InterviewSessionResponse:
    """Retrieve a persisted interview session by ID."""
    return _to_session_response(get_interview_session(db, session_id))
