"""Shared validation for database operations."""

from bson import ObjectId

from .errors import InvalidDataError


def validate_user_id(user_id: ObjectId) -> None:
    """Ensure the supplied user identifier is a MongoDB ObjectId."""
    if not isinstance(user_id, ObjectId):
        raise InvalidDataError("Invalid user ID.")


def validate_run_id(run_id: ObjectId) -> None:
    """Ensure the supplied game session identifier is a MongoDB ObjectId."""
    if not isinstance(run_id, ObjectId):
        raise InvalidDataError("Invalid run ID.")
