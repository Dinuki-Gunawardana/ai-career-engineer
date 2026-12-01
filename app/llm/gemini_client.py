"""Isolated Google GenAI SDK client wrapper."""

from typing import Any

from google import genai
from google.genai import errors

from app.llm.config import GeminiConfig
from app.llm.exceptions import (
    LLMAuthenticationError,
    LLMError,
    LLMModelNotFoundError,
    LLMRateLimitError,
    LLMRequestError,
)


def _normalize_model_name(name: str) -> str:
    return name.removeprefix("models/").strip()


def _map_status_error(code: int | None, message: str) -> LLMError:
    if code in (401, 403):
        return LLMAuthenticationError(f"Gemini authentication failed (HTTP {code}).")
    if code == 404:
        return LLMModelNotFoundError(f"Gemini model not found (HTTP 404): {message}")
    if code == 429:
        return LLMRateLimitError("Gemini rate limit or quota exceeded (HTTP 429).")
    return LLMRequestError(f"Gemini API error (HTTP {code}): {message}")


def _map_exception(exc: Exception) -> LLMError:
    if isinstance(exc, errors.APIError):
        code = getattr(exc, "code", None)
        message = getattr(exc, "message", None) or "Gemini API request failed."
        return _map_status_error(code, message)

    status_code = getattr(exc, "status_code", None)
    if isinstance(status_code, int):
        return _map_status_error(status_code, type(exc).__name__)

    return LLMRequestError(f"Gemini request failed: {type(exc).__name__}")


class GeminiClient:
    """Reusable Gemini API client built on the official google-genai SDK."""

    def __init__(
        self,
        config: GeminiConfig,
        *,
        sdk_client: Any | None = None,
    ) -> None:
        self._config = config
        self._client = sdk_client if sdk_client is not None else genai.Client(api_key=config.api_key)

    @property
    def model(self) -> str:
        """Return the configured Gemini model identifier."""
        return self._config.model

    def list_available_models(self) -> list[str]:
        """Return normalized model names available to the configured API key."""
        try:
            models = self._client.models.list()
            names: list[str] = []
            for item in models:
                raw_name = getattr(item, "name", None)
                if isinstance(raw_name, str) and raw_name.strip():
                    names.append(_normalize_model_name(raw_name))
            return names
        except Exception as exc:
            raise _map_exception(exc) from exc

    def is_model_available(self, model_name: str | None = None) -> bool:
        """Check whether the target model is listed as available."""
        target = _normalize_model_name(model_name or self._config.model)
        return target in self.list_available_models()

    def generate_text(self, prompt: str) -> str:
        """Generate a text response for a prompt using the configured Gemini model."""
        cleaned_prompt = prompt.strip()
        if not cleaned_prompt:
            raise ValueError("Prompt must not be empty.")

        try:
            interaction = self._client.interactions.create(
                model=self._config.model,
                input=cleaned_prompt,
                store=False,
            )
        except Exception as exc:
            raise _map_exception(exc) from exc

        return (getattr(interaction, "output_text", None) or "").strip()
