"""Pydantic models for interview sessions, questions, tool calls, and evaluations."""

from typing import Annotated, Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas import CandidateProfile, JobRequirements

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

QuestionCategory = Literal["technical", "practical", "behavioral"]
SessionStatus = Literal["initialized", "in_progress", "completed"]
RelevanceRating = Literal["high", "moderate", "low"]
AccuracyRating = Literal["strong", "partial", "needs_improvement", "not_applicable"]
ClarityRating = Literal["clear", "adequate", "unclear"]
DepthRating = Literal["deep", "moderate", "surface"]


class InterviewQuestion(BaseModel):
    """A single interview question tailored to the candidate and target role."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    question_id: NonEmptyStr
    question: NonEmptyStr
    category: QuestionCategory
    target_skill: NonEmptyStr | None = None
    rationale: NonEmptyStr


class AnswerEvaluation(BaseModel):
    """Qualitative, evidence-aware evaluation of a candidate's interview answer."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    relevance: RelevanceRating
    technical_accuracy: AccuracyRating
    clarity: ClarityRating
    depth: DepthRating
    evidence_observed: list[NonEmptyStr] = Field(default_factory=list)
    subjective_feedback: NonEmptyStr
    improvement_suggestions: list[NonEmptyStr] = Field(default_factory=list)


class InterviewTurn(BaseModel):
    """A question-and-answer turn within an interview session."""

    question: InterviewQuestion
    answer: str | None = None
    evaluation: AnswerEvaluation | None = None


class ToolCallRecord(BaseModel):
    """Audit record of a tool invocation performed by the interview agent."""

    model_config = ConfigDict(frozen=True)

    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    succeeded: bool
    summary: str


class InterviewSession(BaseModel):
    """Tracks the full lifecycle of a structured interview session."""

    session_id: NonEmptyStr = Field(default_factory=lambda: uuid4().hex[:12])
    candidate: CandidateProfile
    job: JobRequirements
    status: SessionStatus = "initialized"
    max_questions: int = Field(default=5, ge=1, le=20)
    turns: list[InterviewTurn] = Field(default_factory=list)
    tool_history: list[ToolCallRecord] = Field(default_factory=list)

    @property
    def asked_questions(self) -> list[str]:
        """Return all questions already asked in this session."""
        return [turn.question.question for turn in self.turns]

    @property
    def current_unanswered_turn(self) -> InterviewTurn | None:
        """Return the latest turn if it has not yet been answered."""
        if not self.turns:
            return None
        latest = self.turns[-1]
        return latest if latest.answer is None else None

    @property
    def is_completed(self) -> bool:
        """Return True when the session has ended."""
        return self.status == "completed"

    def complete(self) -> None:
        """Mark the interview session as completed."""
        self.status = "completed"
