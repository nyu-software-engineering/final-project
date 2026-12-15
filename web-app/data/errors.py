"""Custom exceptions for database operations."""


class DataStoreError(Exception):
    """Raised when a database operation fails."""


class DatabaseConfigurationError(DataStoreError):
    """Raised when database configuration is missing or invalid."""


class DuplicateUserError(DataStoreError):
    """Raised when a username or email already exists."""


class UserNotFoundError(DataStoreError):
    """Raised when a required user does not exist."""


class InvalidDataError(DataStoreError):
    """Raised when supplied data is invalid."""


class RunNotFoundError(DataStoreError):
    """Raised when a game session is missing or belongs to another player."""


class RunConflictError(DataStoreError):
    """Raised when a completed game receives conflicting results."""
