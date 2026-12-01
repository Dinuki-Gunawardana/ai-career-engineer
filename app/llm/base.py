"""Provider-agnostic LLM client interface."""

from typing import Protocol, TypeVar

from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)


class LLMClient(Protocol):
    """Minimal interface for text and structured-output LLM clients."""

    def generate_text(self, prompt: str) -> str:
        """Generate a text response for the given prompt."""
        ...

    def generate_structured(
        self,
        prompt: str,
        response_schema: type[TModel],
        *,
        system_instruction: str | None = None,
    ) -> TModel:
        """Generate and validate a structured response matching response_schema."""
        ...
