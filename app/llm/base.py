"""Provider-agnostic LLM client interface."""

from typing import Protocol


class LLMClient(Protocol):
    """Minimal interface for text-generation LLM clients."""

    def generate_text(self, prompt: str) -> str:
        """Generate a text response for the given prompt."""
        ...
