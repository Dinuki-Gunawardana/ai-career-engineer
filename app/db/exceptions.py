"""Database configuration and repository exceptions."""


class DatabaseError(Exception):
    """Base exception for database errors."""


class DatabaseConfigurationError(DatabaseError):
    """Raised when required database configuration is missing or invalid."""


class RecordNotFoundError(DatabaseError):
    """Raised when a requested database record does not exist."""
