"""Custom exceptions for database operations."""


class DataStoreError(Exception):
    """Raised when a database operation fails."""


class DatabaseConfigurationError(DataStoreError):
    """Raised when database configuration is missing or invalid."""
