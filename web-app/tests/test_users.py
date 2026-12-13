"""Unit tests for user account persistence."""

from unittest.mock import MagicMock

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError, OperationFailure

from data.errors import DataStoreError, DuplicateUserError, InvalidDataError
from data.users import (
    create_user,
    get_auth_user_by_email,
    get_auth_user_by_username,
    get_user_by_id,
    normalize_identifier,
)


@pytest.fixture(autouse=True)
def mock_default_settings(monkeypatch):
    """Isolate account tests from pending gameplay defaults."""
    monkeypatch.setattr("data.users.get_default_settings", lambda: {})


@pytest.mark.parametrize(
    "value, expected",
    [
        ("Biniam", "biniam"),
        ("  BINIAM  ", "biniam"),
        ("Player@Example.COM", "player@example.com"),
    ],
)
def test_normalize_identifier(value, expected):
    """Normalize usernames and email addresses."""
    assert normalize_identifier(value) == expected


@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_invalid_identifier(value):
    """Reject empty and invalid identifiers."""
    with pytest.raises(InvalidDataError):
        normalize_identifier(value)


def test_create_user():
    """Store normalized identifiers and return public information."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.insert_one.return_value.inserted_id = user_id

    result = create_user(db, "Biniam", "Biniam@Example.com", "dummy_hash")

    db.users.insert_one.assert_called_once()
    stored_user = db.users.insert_one.call_args.args[0]

    assert stored_user["username_normalized"] == "biniam"
    assert stored_user["email_normalized"] == "biniam@example.com"
    assert stored_user["password_hash"] == "dummy_hash"
    assert stored_user["settings"] == {}
    assert result["_id"] == user_id
    assert result["username"] == "Biniam"
    assert "password_hash" not in result
    assert "email" not in result


@pytest.mark.parametrize("password_hash", ["", "   ", None])
def test_invalid_password_hash(password_hash):
    """Reject missing or empty password hashes."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        create_user(db, "Biniam", "user@example.com", password_hash)

    db.users.insert_one.assert_not_called()


def test_duplicate_user():
    """Reject duplicate account identifiers."""
    db = MagicMock()
    db.users.insert_one.side_effect = DuplicateKeyError("Duplicate user")

    with pytest.raises(DuplicateUserError):
        create_user(db, "Biniam", "user@example.com", "dummy_hash")


def test_create_user_failure():
    """Handle database insertion failures."""
    db = MagicMock()
    db.users.insert_one.side_effect = OperationFailure("Insert failed")

    with pytest.raises(DataStoreError):
        create_user(db, "Biniam", "user@example.com", "dummy_hash")


def test_get_user_by_id():
    """Return public account information without private fields."""
    db = MagicMock()
    user_id = ObjectId()

    db.users.find_one.return_value = {
        "_id": user_id,
        "username": "Biniam",
        "settings": {},
        "created_at": "2026-12-13",
        "password_hash": "dummy_hash",
        "email": "user@example.com",
    }

    result = get_user_by_id(db, user_id)

    assert result["_id"] == user_id
    assert result["username"] == "Biniam"
    assert "password_hash" not in result
    assert "email" not in result


def test_missing_user():
    """Return None when an account does not exist."""
    db = MagicMock()
    db.users.find_one.return_value = None

    assert get_user_by_id(db, ObjectId()) is None


def test_invalid_user_id():
    """Reject invalid MongoDB identifiers."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        get_user_by_id(db, "invalid_id")

    db.users.find_one.assert_not_called()


def test_get_user_failure():
    """Handle database retrieval failures."""
    db = MagicMock()
    db.users.find_one.side_effect = OperationFailure("Lookup failed")

    with pytest.raises(DataStoreError):
        get_user_by_id(db, ObjectId())


def test_authentication_by_username():
    """Retrieve authentication details using a normalized username."""
    db = MagicMock()
    db.users.find_one.return_value = {"password_hash": "dummy_hash"}

    result = get_auth_user_by_username(db, " BINIAM ")

    assert result["password_hash"] == "dummy_hash"
    assert db.users.find_one.call_args.args[0] == {"username_normalized": "biniam"}


def test_authentication_by_email():
    """Retrieve authentication details using a normalized email."""
    db = MagicMock()
    db.users.find_one.return_value = {"password_hash": "dummy_hash"}

    result = get_auth_user_by_email(db, " User@Example.COM ")

    assert result["password_hash"] == "dummy_hash"
    assert db.users.find_one.call_args.args[0] == {
        "email_normalized": "user@example.com"
    }


def test_authentication_lookup_failure():
    """Handle database errors during authentication lookup."""
    db = MagicMock()
    db.users.find_one.side_effect = OperationFailure("Lookup failed")

    with pytest.raises(DataStoreError):
        get_auth_user_by_username(db, "Biniam")
