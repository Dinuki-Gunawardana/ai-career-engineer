"""Centralized exception-to-HTTP-response mapping for FastAPI."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.agent import InterviewAgentError, SessionStateError
from app.db import DatabaseConfigurationError, DatabaseError, RecordNotFoundError
from app.extractors import ExtractionError
from app.llm import (
    LLMAuthenticationError,
    LLMConfigurationError,
    LLMError,
    LLMRateLimitError,
    LLMServiceUnavailableError,
    LLMTimeoutError,
)
from app.parsers import DocumentParseError
from app.recommendations import RecommendationError


def _error_response(status_code: int, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detail})


def _status_for_llm_cause(exc: Exception) -> int:
    cause = exc.__cause__
    if isinstance(cause, (LLMConfigurationError, LLMServiceUnavailableError)):
        return status.HTTP_503_SERVICE_UNAVAILABLE
    if isinstance(cause, LLMTimeoutError):
        return status.HTTP_504_GATEWAY_TIMEOUT
    if isinstance(cause, LLMRateLimitError):
        return status.HTTP_429_TOO_MANY_REQUESTS
    if isinstance(cause, LLMError):
        return status.HTTP_502_BAD_GATEWAY
    return status.HTTP_422_UNPROCESSABLE_ENTITY


def register_exception_handlers(app: FastAPI) -> None:
    """Register domain exception handlers on the FastAPI application."""

    @app.exception_handler(RecordNotFoundError)
    async def handle_not_found(_request: Request, exc: RecordNotFoundError) -> JSONResponse:
        return _error_response(status.HTTP_404_NOT_FOUND, str(exc))

    @app.exception_handler(DatabaseConfigurationError)
    async def handle_db_config_error(
        _request: Request, exc: DatabaseConfigurationError
    ) -> JSONResponse:
        return _error_response(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))

    @app.exception_handler(DatabaseError)
    async def handle_db_error(_request: Request, _exc: DatabaseError) -> JSONResponse:
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "A database error occurred.",
        )

    @app.exception_handler(LLMConfigurationError)
    async def handle_llm_config_error(
        _request: Request, exc: LLMConfigurationError
    ) -> JSONResponse:
        return _error_response(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))

    @app.exception_handler(LLMAuthenticationError)
    async def handle_llm_auth_error(
        _request: Request, _exc: LLMAuthenticationError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_502_BAD_GATEWAY,
            "Upstream LLM authentication failed.",
        )

    @app.exception_handler(LLMRateLimitError)
    async def handle_llm_rate_limit(
        _request: Request, _exc: LLMRateLimitError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Upstream LLM rate limit exceeded. Please retry later.",
        )

    @app.exception_handler(LLMServiceUnavailableError)
    async def handle_llm_unavailable(
        _request: Request, exc: LLMServiceUnavailableError
    ) -> JSONResponse:
        return _error_response(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))

    @app.exception_handler(LLMTimeoutError)
    async def handle_llm_timeout(
        _request: Request, exc: LLMTimeoutError
    ) -> JSONResponse:
        return _error_response(status.HTTP_504_GATEWAY_TIMEOUT, str(exc))

    @app.exception_handler(DocumentParseError)
    async def handle_parse_error(_request: Request, exc: DocumentParseError) -> JSONResponse:
        return _error_response(status.HTTP_400_BAD_REQUEST, str(exc))

    @app.exception_handler(SessionStateError)
    async def handle_session_state(
        _request: Request, exc: SessionStateError
    ) -> JSONResponse:
        return _error_response(status.HTTP_409_CONFLICT, str(exc))

    @app.exception_handler(ExtractionError)
    async def handle_extraction_error(
        _request: Request, exc: ExtractionError
    ) -> JSONResponse:
        return _error_response(_status_for_llm_cause(exc), str(exc))

    @app.exception_handler(RecommendationError)
    async def handle_recommendation_error(
        _request: Request, exc: RecommendationError
    ) -> JSONResponse:
        return _error_response(_status_for_llm_cause(exc), str(exc))

    @app.exception_handler(InterviewAgentError)
    async def handle_agent_error(
        _request: Request, exc: InterviewAgentError
    ) -> JSONResponse:
        return _error_response(_status_for_llm_cause(exc), str(exc))
