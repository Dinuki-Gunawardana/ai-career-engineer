"""Tool-using interview agent for question generation and answer evaluation."""

import json
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.agent.exceptions import (
    InterviewAgentError,
    SessionStateError,
    ToolExecutionError,
)
from app.agent.models import (
    AnswerEvaluation,
    InterviewQuestion,
    InterviewSession,
    InterviewTurn,
    QuestionCategory,
    ToolCallRecord,
)
from app.agent.tools import ToolRegistry, build_interview_tool_registry
from app.llm import LLMClient, LLMError
from app.rag import KnowledgeRetriever
from app.schemas import CandidateProfile, JobRequirements

_TOOL_SELECTION_SYSTEM_INSTRUCTION = (
    "You are an interview planning assistant. "
    "Select up to 2 relevant tools from the available allow-listed tools to gather "
    "context before generating the next interview question."
)

_QUESTION_SYSTEM_INSTRUCTION = (
    "You are a technical career interviewer. "
    "Generate one clear, relevant interview question tailored to the target job, "
    "candidate experience, and skill gaps. "
    "Do NOT repeat or paraphrase any previously asked question."
)

_EVALUATION_SYSTEM_INSTRUCTION = (
    "You are an objective interview evaluator. "
    "Assess the candidate's answer for relevance, technical accuracy, clarity, and depth. "
    "Clearly separate concrete evidence observed in the answer from subjective feedback. "
    "Do not present any numeric score as an objective measure of candidate ability."
)


class _PlannedToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class _ToolSelectionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_calls: list[_PlannedToolCall] = Field(default_factory=list)


class _GeneratedQuestionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str
    category: QuestionCategory
    target_skill: str | None = None
    rationale: str


def _anonymized_candidate_context(candidate: CandidateProfile) -> dict[str, Any]:
    return {
        "headline": candidate.headline,
        "years_of_experience": candidate.years_of_experience,
        "skills": candidate.skills,
        "experience": [
            {
                "role": exp.role,
                "highlights": exp.highlights[:4],
                "skills_used": exp.skills_used,
            }
            for exp in candidate.experience
        ],
        "projects": [
            {
                "name": proj.name,
                "technologies": proj.technologies,
                "highlights": proj.highlights[:3],
            }
            for proj in candidate.projects
        ],
    }


def _job_context(job: JobRequirements) -> dict[str, Any]:
    return {
        "title": job.title,
        "required_skills": job.required_skills,
        "preferred_skills": job.preferred_skills,
        "responsibilities": job.responsibilities[:6],
    }


class InterviewAgent:
    """Modular, provider-independent interview agent with allow-listed tool use."""

    def __init__(
        self,
        llm_client: LLMClient,
        *,
        retriever: KnowledgeRetriever | None = None,
        tool_registry_factory: Any | None = None,
    ) -> None:
        self._llm = llm_client
        self._retriever = retriever
        self._registry_factory = tool_registry_factory

    def create_session(
        self,
        candidate: CandidateProfile,
        job: JobRequirements,
        *,
        max_questions: int = 5,
        session_id: str | None = None,
    ) -> InterviewSession:
        """Initialize a new interview session."""
        kwargs: dict[str, Any] = {
            "candidate": candidate,
            "job": job,
            "max_questions": max_questions,
        }
        if session_id is not None:
            kwargs["session_id"] = session_id
        return InterviewSession(**kwargs)

    def _get_registry(self, session: InterviewSession) -> ToolRegistry:
        if self._registry_factory is not None:
            return self._registry_factory(session.candidate, session.job)
        return build_interview_tool_registry(
            session.candidate,
            session.job,
            retriever=self._retriever,
        )

    def _plan_and_run_tools(
        self,
        session: InterviewSession,
        registry: ToolRegistry,
    ) -> list[dict[str, Any]]:
        specs = registry.list_specs()
        if not specs:
            return []

        plan_prompt = (
            "Select tools to inspect before asking the next interview question.\n\n"
            f"AVAILABLE TOOLS:\n{json.dumps(specs, indent=2)}\n\n"
            f"JOB:\n{json.dumps(_job_context(session.job), indent=2)}\n\n"
            f"PREVIOUSLY ASKED QUESTIONS:\n{json.dumps(session.asked_questions)}"
        )
        try:
            plan = self._llm.generate_structured(
                plan_prompt,
                _ToolSelectionPlan,
                system_instruction=_TOOL_SELECTION_SYSTEM_INSTRUCTION,
            )
        except LLMError as exc:
            raise InterviewAgentError(f"Tool selection failed: {exc}") from exc

        tool_outputs: list[dict[str, Any]] = []
        for planned in plan.tool_calls[:2]:
            try:
                output = registry.execute(planned.tool_name, planned.arguments)
                session.tool_history.append(
                    ToolCallRecord(
                        tool_name=planned.tool_name,
                        arguments=planned.arguments,
                        succeeded=True,
                        summary=f"Executed {planned.tool_name} successfully.",
                    )
                )
                tool_outputs.append({"tool": planned.tool_name, "output": output})
            except ToolExecutionError as exc:
                session.tool_history.append(
                    ToolCallRecord(
                        tool_name=planned.tool_name,
                        arguments=planned.arguments,
                        succeeded=False,
                        summary=str(exc),
                    )
                )
        return tool_outputs

    def next_question(self, session: InterviewSession) -> InterviewQuestion:
        """Select tools, gather context, and generate the next unique interview question."""
        if session.is_completed:
            raise SessionStateError("Cannot generate a question for a completed session.")
        if session.current_unanswered_turn is not None:
            raise SessionStateError(
                "Current question must be answered before requesting the next question."
            )
        if len(session.turns) >= session.max_questions:
            session.complete()
            raise SessionStateError("Maximum number of interview questions reached.")

        registry = self._get_registry(session)
        tool_outputs = self._plan_and_run_tools(session, registry)

        question_prompt = (
            "Generate the next interview question.\n\n"
            f"CANDIDATE CONTEXT:\n{json.dumps(_anonymized_candidate_context(session.candidate), indent=2)}\n\n"
            f"JOB REQUIREMENTS:\n{json.dumps(_job_context(session.job), indent=2)}\n\n"
            f"TOOL OUTPUTS:\n{json.dumps(tool_outputs, indent=2)}\n\n"
            f"PREVIOUSLY ASKED QUESTIONS (DO NOT REPEAT):\n{json.dumps(session.asked_questions, indent=2)}"
        )
        try:
            generated = self._llm.generate_structured(
                question_prompt,
                _GeneratedQuestionPayload,
                system_instruction=_QUESTION_SYSTEM_INSTRUCTION,
            )
        except LLMError as exc:
            raise InterviewAgentError(f"Question generation failed: {exc}") from exc

        normalized_new = " ".join(generated.question.lower().split())
        existing = {" ".join(q.lower().split()) for q in session.asked_questions}
        if normalized_new in existing:
            raise InterviewAgentError("Generated question duplicates a previously asked question.")

        question = InterviewQuestion(
            question_id=f"q{len(session.turns) + 1}_{uuid4().hex[:6]}",
            question=generated.question,
            category=generated.category,
            target_skill=generated.target_skill,
            rationale=generated.rationale,
        )
        session.turns.append(InterviewTurn(question=question))
        session.status = "in_progress"
        return question

    def submit_answer(
        self,
        session: InterviewSession,
        answer: str,
    ) -> AnswerEvaluation:
        """Evaluate the candidate's answer to the current pending question."""
        if session.is_completed:
            raise SessionStateError("Cannot submit an answer to a completed session.")
        pending = session.current_unanswered_turn
        if pending is None:
            raise SessionStateError("There is no pending question to answer.")

        cleaned_answer = answer.strip()
        if not cleaned_answer:
            raise ValueError("Answer must not be empty.")

        eval_prompt = (
            "Evaluate the candidate's interview answer.\n\n"
            f"JOB TITLE: {session.job.title}\n"
            f"QUESTION ({pending.question.category}): {pending.question.question}\n"
            f"TARGET SKILL: {pending.question.target_skill or 'general'}\n\n"
            f"CANDIDATE ANSWER:\n{cleaned_answer}"
        )
        try:
            evaluation = self._llm.generate_structured(
                eval_prompt,
                AnswerEvaluation,
                system_instruction=_EVALUATION_SYSTEM_INSTRUCTION,
            )
        except LLMError as exc:
            raise InterviewAgentError(f"Answer evaluation failed: {exc}") from exc

        pending.answer = cleaned_answer
        pending.evaluation = evaluation
        if len(session.turns) >= session.max_questions:
            session.complete()
        return evaluation

    def finish_session(self, session: InterviewSession) -> InterviewSession:
        """Explicitly mark an interview session as completed."""
        session.complete()
        return session
