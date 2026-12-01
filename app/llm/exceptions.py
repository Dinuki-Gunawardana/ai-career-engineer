"""Exceptions for LLM configuration and provider requests."""


class LLMError(Exception):
    """Base exception for LLM provider errors."""


class LLMConfigurationError(LLMError):
    """Raised when required LLM configuration is missing or invalid."""


class LLMAuthenticationError(LLMError):
    """Raised when provider authentication or authorization fails."""


class LLMRateLimitError(LLMError):
    """Raised when provider rate limits or quotas are exceeded."""


class LLMModelNotFoundError(LLMError):
    """Raised when the configured model is not available."""


class LLMRequestError(LLMError):
    """Raised when an LLM request fails due to API or network errors."""


class LLMServiceUnavailableError(LLMError):
    """Raised when the LLM provider is temporarily unavailable (HTTP 503)."""


class LLMTimeoutError(LLMError):
    """Raised when an LLM request times out."""


class LLMResponseValidationError(LLMError):
    """Raised when an LLM response is empty, malformed JSON, or fails schema validation."""
