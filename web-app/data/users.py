"""User account persistence and retrieval."""

from datetime import datetime, timezone

from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, PyMongoError


from .settings import get_default_settings
from .validation import validate_user_id

from .errors import (
    DataStoreError,
    DuplicateUserError,
    InvalidDataError,
    UserNotFoundError,
)


def normalize_identifier(value: str) -> str:
    """Normalize account identifiers for consistent lookups."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidDataError("Account identifier cannot be empty.")

    return value.strip().lower()


def _public_user(user: dict) -> dict:
    """Return only public user information."""
    return {
        "_id": user["_id"],
        "username": user["username"],
        "settings": user["settings"],
        "created_at": user["created_at"],
    }


def create_user(
    db: Database,
    username: str,
    email: str,
    password_hash: str,
) -> dict:
    """Create a user account and return its public information."""
    normalized_username = normalize_identifier(username)
    normalized_email = normalize_identifier(email)

    if not isinstance(password_hash, str) or not password_hash.strip():
        raise InvalidDataError("A password hash is required.")

    user = {
        "username": username.strip(),
        "username_normalized": normalized_username,
        "email": email.strip(),
        "email_normalized": normalized_email,
        "password_hash": password_hash,
        "settings": get_default_settings(),
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = db.users.insert_one(user)
    except DuplicateKeyError as error:
        raise DuplicateUserError("Username or email already exists.") from error
    except PyMongoError as error:
        raise DataStoreError("Failed to create user account.") from error

    user["_id"] = result.inserted_id
    return _public_user(user)


def get_user_by_id(db: Database, user_id: ObjectId) -> dict | None:
    """Retrieve public account information by user ID."""
    validate_user_id(user_id)

    try:
        user = db.users.find_one(
            {"_id": user_id},
            {
                "username": 1,
                "settings": 1,
                "created_at": 1,
            },
        )
    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve user.") from error

    return _public_user(user) if user else None


def _get_auth_user(
    db: Database,
    field: str,
    value: str,
) -> dict | None:
    """Retrieve account credentials for internal authentication."""
    normalized_value = normalize_identifier(value)

    try:
        return db.users.find_one(
            {field: normalized_value},
            {
                "username": 1,
                "email": 1,
                "password_hash": 1,
            },
        )
    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve authentication record.") from error


def get_auth_user_by_username(
    db: Database,
    username: str,
) -> dict | None:
    """Retrieve an authentication record by username."""
    return _get_auth_user(db, "username_normalized", username)


def get_auth_user_by_email(
    db: Database,
    email: str,
) -> dict | None:
    """Retrieve an authentication record by email."""
    return _get_auth_user(db, "email_normalized", email)


def require_user_exists(db: Database, user_id: ObjectId) -> None:
    """Raise an error when the requested player account does not exist."""
    validate_user_id(user_id)

    try:
        user = db.users.find_one(
            {"_id": user_id},
            {"_id": 1},
        )
    except PyMongoError as error:
        raise DataStoreError("Failed to verify player existence.") from error

    if user is None:
        raise UserNotFoundError("Player account does not exist.")
