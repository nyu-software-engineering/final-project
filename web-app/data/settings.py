"""Player preference management."""

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .errors import DataStoreError, InvalidDataError, UserNotFoundError
from .validation import validate_user_id

MIN_SENSITIVITY = 0
MAX_SENSITIVITY = 100
DEFAULT_SENSITIVITY = 50
DEFAULT_INPUT_METHOD = "voice"

SUPPORTED_INPUT_METHODS = ("voice", "keyboard")
SUPPORTED_SETTINGS = ("microphone_sensitivity", "preferred_input_method")


def get_default_settings() -> dict:
    """Return default preferences for newly registered players."""
    return {
        "microphone_sensitivity": DEFAULT_SENSITIVITY,
        "preferred_input_method": DEFAULT_INPUT_METHOD,
    }


def _validate_settings_patch(settings_patch: dict) -> None:
    """Validate supported player preferences and their values."""
    if not isinstance(settings_patch, dict) or not settings_patch:
        raise InvalidDataError("A non-empty settings dictionary is required.")

    for field in settings_patch:
        if field not in SUPPORTED_SETTINGS:
            raise InvalidDataError("Unsupported settings field.")

    if "microphone_sensitivity" in settings_patch:
        sensitivity = settings_patch["microphone_sensitivity"]

        if isinstance(sensitivity, bool) or not isinstance(sensitivity, int):
            raise InvalidDataError("Microphone sensitivity must be an integer.")

        if not MIN_SENSITIVITY <= sensitivity <= MAX_SENSITIVITY:
            raise InvalidDataError("Microphone sensitivity must be between 0 and 100.")

    if "preferred_input_method" in settings_patch:
        method = settings_patch["preferred_input_method"]

        if method not in SUPPORTED_INPUT_METHODS:
            raise InvalidDataError("Input method must be voice or keyboard.")


def get_settings(db: Database, user_id: ObjectId) -> dict | None:
    """Retrieve player preferences without exposing account information."""
    if not isinstance(user_id, ObjectId):
        raise InvalidDataError("Invalid user ID.")

    try:
        user = db.users.find_one(
            {"_id": user_id},
            {"settings": 1, "_id": 0},
        )
    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve player settings.") from error

    return user["settings"] if user is not None else None


def update_settings(
    db: Database,
    user_id: ObjectId,
    settings_patch: dict,
) -> dict:
    """Atomically update selected preferences and return the new settings."""
    validate_user_id(user_id)

    _validate_settings_patch(settings_patch)

    updates = {f"settings.{field}": value for field, value in settings_patch.items()}

    try:
        user = db.users.find_one_and_update(
            {"_id": user_id},
            {"$set": updates},
            projection={"settings": 1, "_id": 0},
            return_document=ReturnDocument.AFTER,
        )
    except PyMongoError as error:
        raise DataStoreError("Failed to update player settings.") from error

    if user is None:
        raise UserNotFoundError("Player account does not exist.")

    return user["settings"]
