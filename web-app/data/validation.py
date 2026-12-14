"""Shared validation for database operations."""

from bson import ObjectId

from .errors import InvalidDataError


def validate_user_id(user_id: ObjectId) -> None:
    """Ensure the supplied user identifier is a MongoDB ObjectId."""
    if not isinstance(user_id, ObjectId):
        raise InvalidDataError("Invalid user ID.")
