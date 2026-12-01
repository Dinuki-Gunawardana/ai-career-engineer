"""Exceptions for the tool-using interview agent."""


class InterviewAgentError(Exception):
    """Base exception for interview agent and session errors."""


class SessionStateError(InterviewAgentError):
    """Raised when an operation is invalid for the current interview session state."""


class ToolExecutionError(InterviewAgentError):
    """Raised when tool lookup, input validation, or execution fails."""
