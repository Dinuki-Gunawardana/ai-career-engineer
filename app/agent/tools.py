"""Allow-listed tool registry and domain tools for the interview agent."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from app.agent.exceptions import ToolExecutionError
from app.matching import match_skills
from app.rag import KnowledgeRetriever
from app.recommendations import extract_skill_evidence
from app.schemas import CandidateProfile, JobRequirements

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class MatchSkillsToolInput(BaseModel):
    """Validated input for the match_candidate_skills tool."""

    model_config = ConfigDict(extra="forbid")

    required_weight: float = Field(default=0.8, ge=0.0, le=1.0)
    preferred_weight: float = Field(default=0.2, ge=0.0, le=1.0)


class ExtractEvidenceToolInput(BaseModel):
    """Validated input for the extract_skill_evidence tool."""

    model_config = ConfigDict(extra="forbid")

    target_skills: list[NonEmptyStr] | None = None


class RetrieveKnowledgeToolInput(BaseModel):
    """Validated input for the retrieve_career_knowledge tool."""

    model_config = ConfigDict(extra="forbid")

    query: NonEmptyStr
    top_k: int = Field(default=3, ge=1, le=10)


@dataclass(frozen=True)
class RegisteredTool:
    """Metadata and handler for a single allow-listed agent tool."""

    name: str
    description: str
    input_schema: type[BaseModel]
    handler: Callable[[BaseModel], dict[str, Any]]


class ToolRegistry:
    """Safe, allow-listed registry that validates inputs before executing tools."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(
        self,
        name: str,
        description: str,
        input_schema: type[BaseModel],
        handler: Callable[[Any], dict[str, Any]],
    ) -> None:
        """Register a named tool with its Pydantic input schema."""
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("Tool name must not be empty.")
        self._tools[cleaned] = RegisteredTool(
            name=cleaned,
            description=description.strip(),
            input_schema=input_schema,
            handler=handler,
        )

    def available_tool_names(self) -> list[str]:
        """Return registered tool names in registration order."""
        return list(self._tools.keys())

    def list_specs(self) -> list[dict[str, Any]]:
        """Return JSON-serializable tool descriptions and parameter schemas."""
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.input_schema.model_json_schema(),
            }
            for tool in self._tools.values()
        ]

    def execute(self, name: str, raw_arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Validate arguments and execute an allow-listed tool safely."""
        tool = self._tools.get(name)
        if tool is None:
            raise ToolExecutionError(f"Unknown or disallowed tool: '{name}'.")

        try:
            validated_args = tool.input_schema.model_validate(raw_arguments or {})
        except ValidationError as exc:
            raise ToolExecutionError(f"Invalid arguments for tool '{name}': {exc}") from exc

        try:
            return tool.handler(validated_args)
        except ToolExecutionError:
            raise
        except Exception as exc:
            raise ToolExecutionError(f"Tool '{name}' failed: {exc}") from exc


def build_interview_tool_registry(
    candidate: CandidateProfile,
    job: JobRequirements,
    *,
    retriever: KnowledgeRetriever | None = None,
) -> ToolRegistry:
    """Build a standard allow-listed ToolRegistry scoped to a candidate and job."""
    registry = ToolRegistry()

    def _run_match_skills(args: MatchSkillsToolInput) -> dict[str, Any]:
        result = match_skills(
            candidate,
            job,
            required_weight=args.required_weight,
            preferred_weight=args.preferred_weight,
        )
        return {
            "matched_required_skills": result.matched_required_skills,
            "matched_preferred_skills": result.matched_preferred_skills,
            "missing_required_skills": result.missing_required_skills,
            "missing_preferred_skills": result.missing_preferred_skills,
            "overall_score": result.score.overall_score,
        }

    def _run_extract_evidence(args: ExtractEvidenceToolInput) -> dict[str, Any]:
        report = extract_skill_evidence(candidate, target_skills=args.target_skills)
        return {
            "supported_skills": report.supported_skills,
            "unsupported_skills": report.unsupported_skills,
            "evidence_by_skill": {
                skill: [
                    {
                        "evidence_type": item.evidence_type,
                        "source_label": item.source_label,
                        "excerpt": item.excerpt,
                    }
                    for item in items
                ]
                for skill, items in report.evidence_by_skill.items()
            },
        }

    registry.register(
        name="match_candidate_skills",
        description="Compare candidate skills against job required and preferred skills.",
        input_schema=MatchSkillsToolInput,
        handler=_run_match_skills,
    )
    registry.register(
        name="extract_skill_evidence",
        description="Extract explicit and inferred CV evidence supporting candidate skills.",
        input_schema=ExtractEvidenceToolInput,
        handler=_run_extract_evidence,
    )

    if retriever is not None:

        def _run_retrieve_knowledge(args: RetrieveKnowledgeToolInput) -> dict[str, Any]:
            chunks = retriever.retrieve(args.query, top_k=args.top_k)
            return {
                "chunks": [
                    {
                        "source": chunk.document.source,
                        "score": chunk.score,
                        "text": chunk.document.text,
                    }
                    for chunk in chunks
                ]
            }

        registry.register(
            name="retrieve_career_knowledge",
            description="Retrieve relevant technical or interview reference notes from the knowledge base.",
            input_schema=RetrieveKnowledgeToolInput,
            handler=_run_retrieve_knowledge,
        )

    return registry
