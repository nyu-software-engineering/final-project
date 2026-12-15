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


MIN_INT64 = -(2**63)
MAX_INT64 = 2**63 - 1


def validate_seed(seed: int) -> None:
    """Ensure the game seed fits within a signed BSON integer."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise InvalidDataError("Game seed must be an integer.")

    if not MIN_INT64 <= seed <= MAX_INT64:
        raise InvalidDataError("Game seed exceeds the supported integer range.")


def validate_required_text(value: str, field: str) -> None:
    """Ensure a required text field contains a meaningful value."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidDataError(f"{field} must be a non-empty string.")


def validate_result_value(value: int, field: str) -> None:
    """Validate a non-negative integer supplied by the scoring backend."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidDataError(f"{field} must be an integer.")

    if not 0 <= value <= MAX_INT64:
        raise InvalidDataError(f"{field} must be a supported non-negative integer.")


RESULT_FIELDS = ("score", "bananas_collected", "xp_awarded")


def validate_game_result(result: dict) -> None:
    """Validate the structure and values of a completed game result."""
    if not isinstance(result, dict):
        raise InvalidDataError("Game result must be a dictionary.")

    if set(result) != set(RESULT_FIELDS):
        raise InvalidDataError(
            "Game result must contain only score, bananas_collected and xp_awarded."
        )

    for field in RESULT_FIELDS:
        validate_result_value(result[field], field)


MAX_HISTORY_LIMIT = 100
MAX_LEADERBOARD_LIMIT = 100


def _validate_limit(limit: int, maximum: int, field: str) -> None:
    """Validate a bounded integer query limit."""
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise InvalidDataError(f"{field} must be an integer.")

    if not 1 <= limit <= maximum:
        raise InvalidDataError(f"{field} must be between 1 and {maximum}.")


def validate_history_limit(limit: int) -> None:
    """Validate the requested game history size."""
    _validate_limit(limit, MAX_HISTORY_LIMIT, "History limit")


def validate_leaderboard_limit(limit: int) -> None:
    """Validate the requested leaderboard size."""
    _validate_limit(limit, MAX_LEADERBOARD_LIMIT, "Leaderboard limit")
