"""Unit tests for Gemini configuration and client wrapper (mocked, no live API calls)."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from google.genai import errors
import pytest

from app.llm import (
    GeminiClient,
    GeminiConfig,
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMModelNotFoundError,
    LLMRateLimitError,
    LLMRequestError,
    LLMServiceUnavailableError,
    LLMTimeoutError,
    load_gemini_config,
)


def test_gemini_config_hides_api_key_in_repr() -> None:
    """Ensure API key is never included in config repr output."""
    cfg = GeminiConfig(api_key="test-secret-value", model="gemini-3.8-flash")
    assert "test-secret-value" not in repr(cfg)


def test_load_gemini_config_from_env_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Load GEMINI_API_KEY and GEMINI_MODEL from a given .env file."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=dummy-key-123\nGEMINI_MODEL=gemini-3.8-flash\n",
        encoding="utf-8",
    )

    cfg = load_gemini_config(env_file=env_file)
    assert cfg.api_key == "dummy-key-123"
    assert cfg.model == "gemini-3.8-flash"


def test_load_gemini_config_missing_values_raises(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Raise LLMConfigurationError when required Gemini env vars are missing."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    empty_env = tmp_path / ".env"
    empty_env.write_text("", encoding="utf-8")

    with pytest.raises(LLMConfigurationError, match="GEMINI_API_KEY, GEMINI_MODEL"):
        load_gemini_config(env_file=empty_env)


def test_list_and_check_available_models() -> None:
    """Normalize 'models/' prefix and check model availability."""
    mock_sdk = MagicMock()
    mock_sdk.models.list.return_value = [
        SimpleNamespace(name="models/gemini-3.8-flash"),
        SimpleNamespace(name="models/gemini-3.1-pro-preview"),
    ]

    cfg = GeminiConfig(api_key="dummy-key", model="gemini-3.8-flash")
    client = GeminiClient(cfg, sdk_client=mock_sdk)

    assert client.list_available_models() == [
        "gemini-3.8-flash",
        "gemini-3.1-pro-preview",
    ]
    assert client.is_model_available() is True
    assert client.is_model_available("nonexistent-model") is False


def test_generate_text_uses_interactions_api() -> None:
    """Call interactions.create with store=False and return stripped text."""
    mock_sdk = MagicMock()
    mock_sdk.interactions.create.return_value = SimpleNamespace(
        output_text="  Gemini connection successful.  "
    )

    cfg = GeminiConfig(api_key="dummy-key", model="gemini-3.8-flash")
    client = GeminiClient(cfg, sdk_client=mock_sdk)

    reply = client.generate_text("  Reply with exactly: Gemini connection successful.  ")

    assert reply == "Gemini connection successful."
    mock_sdk.interactions.create.assert_called_once_with(
        model="gemini-3.8-flash",
        input="Reply with exactly: Gemini connection successful.",
        store=False,
    )


def test_generate_text_rejects_empty_prompt() -> None:
    """Reject blank prompts before calling the SDK."""
    mock_sdk = MagicMock()
    cfg = GeminiConfig(api_key="dummy-key", model="gemini-3.8-flash")
    client = GeminiClient(cfg, sdk_client=mock_sdk)

    with pytest.raises(ValueError, match="Prompt must not be empty"):
        client.generate_text("   ")

    mock_sdk.interactions.create.assert_not_called()


@pytest.mark.parametrize(
    ("status_code", "expected_exc"),
    [
        (401, LLMAuthenticationError),
        (403, LLMAuthenticationError),
        (404, LLMModelNotFoundError),
        (429, LLMRateLimitError),
        (500, LLMRequestError),
        (503, LLMServiceUnavailableError),
        (504, LLMTimeoutError),
    ],
)
def test_generate_text_maps_api_errors(
    status_code: int,
    expected_exc: type[Exception],
) -> None:
    """Map google-genai APIError status codes to clean domain exceptions."""
    mock_sdk = MagicMock()
    api_err = errors.APIError(
        code=status_code,
        response_json={"error": {"message": "simulated failure"}},
    )
    mock_sdk.interactions.create.side_effect = api_err

    cfg = GeminiConfig(api_key="dummy-key", model="gemini-3.8-flash")
    client = GeminiClient(cfg, sdk_client=mock_sdk)

    with pytest.raises(expected_exc):
        client.generate_text("Hello")


def test_generate_text_maps_timeout_exception() -> None:
    """Map Python TimeoutError to LLMTimeoutError."""
    mock_sdk = MagicMock()
    mock_sdk.interactions.create.side_effect = TimeoutError("timed out")

    cfg = GeminiConfig(api_key="dummy-key", model="gemini-3.8-flash")
    client = GeminiClient(cfg, sdk_client=mock_sdk)

    with pytest.raises(LLMTimeoutError, match="timed out"):
        client.generate_text("Hello")
