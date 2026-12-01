"""Mocked unit tests for the tool-using interview agent and session lifecycle."""

from unittest.mock import MagicMock

import pytest

from app.agent import (
    AnswerEvaluation,
    InterviewAgent,
    InterviewAgentError,
    SessionStateError,
    ToolExecutionError,
    build_interview_tool_registry,
)
from app.agent.interview_agent import (
    _GeneratedQuestionPayload,
    _PlannedToolCall,
    _ToolSelectionPlan,
)
from app.llm import LLMRequestError
from app.rag import InMemoryVectorStore, KnowledgeDocument, KnowledgeRetriever, ingest_documents
from app.schemas import CandidateProfile, JobRequirements, ProjectItem, WorkExperience


def _sample_candidate() -> CandidateProfile:
    return CandidateProfile(
        full_name="Ada Lovelace",
        headline="Backend Python Engineer",
        location="London, UK",
        years_of_experience=4.0,
        skills=["Python", "PostgreSQL"],
        experience=[
            WorkExperience(
                role="Software Engineer",
                company="Acme Corp",
                skills_used=["Python", "FastAPI"],
                highlights=["Built REST APIs with FastAPI."],
            )
        ],
        projects=[ProjectItem(name="CV Analyzer", technologies=["Python", "Pydantic"])],
    )


def _sample_job() -> JobRequirements:
    return JobRequirements(
        title="Senior Backend Engineer",
        required_skills=["Python", "PostgreSQL", "Docker"],
        preferred_skills=["Kubernetes"],
        responsibilities=["Design scalable Python APIs"],
    )


def test_tool_registry_executes_allowlisted_tools_and_validates_inputs() -> None:
    """Execute match, evidence, and RAG tools and reject unknown or invalid inputs."""
    embedder = type(
        "FakeEmbedder",
        (),
        {
            "embed_text": lambda s, t: [1.0, 0.0],
            "embed_texts": lambda s, ts: [[1.0, 0.0] for _ in ts],
        },
    )()
    store = InMemoryVectorStore()
    ingest_documents(
        [
            KnowledgeDocument(
                doc_id="docker_guide",
                text="Use multi-stage Docker builds for small Python images.",
                source="guides/docker.md",
            )
        ],
        embedder,
        store,
    )
    retriever = KnowledgeRetriever(embedder, store)
    registry = build_interview_tool_registry(_sample_candidate(), _sample_job(), retriever=retriever)

    assert registry.available_tool_names() == [
        "match_candidate_skills",
        "extract_skill_evidence",
        "retrieve_career_knowledge",
    ]

    match_out = registry.execute("match_candidate_skills", {})
    assert "docker" in match_out["missing_required_skills"]

    evidence_out = registry.execute("extract_skill_evidence", {"target_skills": ["python"]})
    assert "python" in evidence_out["supported_skills"]

    rag_out = registry.execute("retrieve_career_knowledge", {"query": "Docker", "top_k": 1})
    assert rag_out["chunks"][0]["source"] == "guides/docker.md"

    with pytest.raises(ToolExecutionError, match="Unknown or disallowed tool"):
        registry.execute("run_shell_command", {"cmd": "whoami"})

    with pytest.raises(ToolExecutionError, match="Invalid arguments"):
        registry.execute("retrieve_career_knowledge", {"query": "   ", "unexpected": 1})


def test_interview_agent_full_lifecycle_with_mocked_llm() -> None:
    """Run session creation, tool use, question generation, and answer evaluation."""
    mock_llm = MagicMock()
    mock_llm.generate_structured.side_effect = [
        # Turn 1 tool selection
        _ToolSelectionPlan(
            tool_calls=[
                _PlannedToolCall(tool_name="match_candidate_skills", arguments={}),
                _PlannedToolCall(tool_name="disallowed_tool", arguments={}),
            ]
        ),
        # Turn 1 question
        _GeneratedQuestionPayload(
            question="How would you containerize your FastAPI service using Docker?",
            category="practical",
            target_skill="docker",
            rationale="Docker is a missing required skill; connects to candidate's FastAPI work.",
        ),
        # Turn 1 evaluation
        AnswerEvaluation(
            relevance="high",
            technical_accuracy="strong",
            clarity="clear",
            depth="moderate",
            evidence_observed=["Described multi-stage Dockerfile with slim Python base image."],
            subjective_feedback="Strong practical grasp of containerizing Python services.",
            improvement_suggestions=["Mention health checks and non-root container users."],
        ),
    ]

    agent = InterviewAgent(mock_llm)
    session = agent.create_session(_sample_candidate(), _sample_job(), max_questions=1)
    assert session.status == "initialized"

    question = agent.next_question(session)
    assert session.status == "in_progress"
    assert question.category == "practical"
    assert question.target_skill == "docker"
    assert len(session.tool_history) == 2
    assert session.tool_history[0].succeeded is True
    assert session.tool_history[1].succeeded is False

    # Confirm candidate PII was not sent to the LLM
    question_prompt = mock_llm.generate_structured.call_args_list[1].args[0]
    assert "Ada Lovelace" not in question_prompt
    assert "London, UK" not in question_prompt

    evaluation = agent.submit_answer(
        session,
        "I use a multi-stage Dockerfile starting from python:3.14-slim.",
    )
    assert evaluation.relevance == "high"
    assert len(evaluation.evidence_observed) == 1
    assert session.status == "completed"
    assert session.is_completed is True


def test_interview_agent_prevents_duplicate_questions() -> None:
    """Reject a generated question that duplicates one already asked."""
    mock_llm = MagicMock()
    mock_llm.generate_structured.side_effect = [
        _ToolSelectionPlan(tool_calls=[]),
        _GeneratedQuestionPayload(
            question="Explain Python async/await.",
            category="technical",
            target_skill="python",
            rationale="Core language skill.",
        ),
        AnswerEvaluation(
            relevance="high",
            technical_accuracy="strong",
            clarity="clear",
            depth="moderate",
            evidence_observed=["Explained event loop and coroutines."],
            subjective_feedback="Clear explanation.",
            improvement_suggestions=[],
        ),
        _ToolSelectionPlan(tool_calls=[]),
        _GeneratedQuestionPayload(
            question="  explain   python async/await. ",
            category="technical",
            target_skill="python",
            rationale="Duplicate.",
        ),
    ]

    agent = InterviewAgent(mock_llm)
    session = agent.create_session(_sample_candidate(), _sample_job(), max_questions=3)

    agent.next_question(session)
    agent.submit_answer(session, "Async/await schedules coroutines on an event loop.")

    with pytest.raises(InterviewAgentError, match="duplicates"):
        agent.next_question(session)


def test_interview_session_state_guards_and_error_wrapping() -> None:
    """Enforce session lifecycle rules and wrap LLM errors."""
    mock_llm = MagicMock()
    agent = InterviewAgent(mock_llm)
    session = agent.create_session(_sample_candidate(), _sample_job(), max_questions=2)

    # Cannot submit answer before a question is asked
    with pytest.raises(SessionStateError, match="no pending question"):
        agent.submit_answer(session, "Some answer")

    # LLM failure during tool planning wraps into InterviewAgentError
    mock_llm.generate_structured.side_effect = LLMRequestError("HTTP 503")
    with pytest.raises(InterviewAgentError, match="Tool selection failed"):
        agent.next_question(session)

    # Completing session blocks further questions and answers
    agent.finish_session(session)
    assert session.is_completed is True
    with pytest.raises(SessionStateError, match="completed session"):
        agent.next_question(session)
    with pytest.raises(SessionStateError, match="completed session"):
        agent.submit_answer(session, "Late answer")
