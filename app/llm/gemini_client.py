"""Isolated Google GenAI SDK client wrapper."""

from typing import Any, TypeVar

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.llm.config import GeminiConfig
from app.llm.exceptions import (
    LLMAuthenticationError,
    LLMError,
    LLMModelNotFoundError,
    LLMRateLimitError,
    LLMRequestError,
    LLMResponseValidationError,
    LLMServiceUnavailableError,
    LLMTimeoutError,
)

TModel = TypeVar("TModel", bound=BaseModel)


def _normalize_model_name(name: str) -> str:
    return name.removeprefix("models/").strip()


def _map_status_error(code: int | None, message: str) -> LLMError:
    if code in (401, 403):
        return LLMAuthenticationError(f"Gemini authentication failed (HTTP {code}).")
    if code == 404:
        return LLMModelNotFoundError(f"Gemini model not found (HTTP 404): {message}")
    if code == 429:
        return LLMRateLimitError("Gemini rate limit or quota exceeded (HTTP 429).")
    if code == 503:
        return LLMServiceUnavailableError(
            "Gemini service is temporarily unavailable (HTTP 503). Please try again shortly."
        )
    if code == 504:
        return LLMTimeoutError("Gemini request timed out (HTTP 504). Please try again.")
    return LLMRequestError(f"Gemini API error (HTTP {code}): {message}")


def _map_exception(exc: Exception) -> LLMError:
    if isinstance(exc, TimeoutError) or "timeout" in type(exc).__name__.lower():
        return LLMTimeoutError("Gemini request timed out. Please try again.")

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
        if sdk_client is not None:
            self._client = sdk_client
        else:
            http_options = types.HttpOptions(
                timeout=max(1, int(config.timeout_seconds * 1000)),
                retry_options=types.HttpRetryOptions(attempts=config.max_attempts),
            )
            self._client = genai.Client(api_key=config.api_key, http_options=http_options)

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

    def generate_structured(
        self,
        prompt: str,
        response_schema: type[TModel],
        *,
        system_instruction: str | None = None,
    ) -> TModel:
        """Generate a JSON response constrained by response_schema and validate it."""
        cleaned_prompt = prompt.strip()
        if not cleaned_prompt:
            raise ValueError("Prompt must not be empty.")

        request_kwargs: dict[str, Any] = {
            "model": self._config.model,
            "input": cleaned_prompt,
            "response_format": response_schema.model_json_schema(),
            "store": False,
        }
        if system_instruction is not None and system_instruction.strip():
            request_kwargs["system_instruction"] = system_instruction.strip()

        try:
            interaction = self._client.interactions.create(**request_kwargs)
        except Exception as exc:
            raise _map_exception(exc) from exc

        raw_output = (getattr(interaction, "output_text", None) or "").strip()
        if not raw_output:
            raise LLMResponseValidationError(
                f"Gemini returned an empty response for {response_schema.__name__}."
            )

        try:
            return response_schema.model_validate_json(raw_output)
        except ValidationError as exc:
            raise LLMResponseValidationError(
                f"Gemini response failed {response_schema.__name__} validation: {exc}"
            ) from exc
