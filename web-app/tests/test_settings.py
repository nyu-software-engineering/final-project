"""Unit tests for player preference management."""

from unittest.mock import MagicMock

import pytest
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

from data.errors import DataStoreError, InvalidDataError, UserNotFoundError
from data.settings import get_default_settings, get_settings, update_settings


def test_default_settings():
    """New players receive the expected default preferences."""
    settings = get_default_settings()

    assert settings == {
        "microphone_sensitivity": 50,
        "preferred_input_method": "voice",
    }


def test_default_settings_are_independent():
    """Changing one player's defaults must not affect another player."""
    first = get_default_settings()
    second = get_default_settings()

    first["microphone_sensitivity"] = 80

    assert second["microphone_sensitivity"] == 50


def test_get_settings():
    """Retrieve only the requested player's preferences."""
    db = MagicMock()
    user_id = ObjectId()
    settings = get_default_settings()

    db.users.find_one.return_value = {"settings": settings}

    result = get_settings(db, user_id)

    assert result == settings
    db.users.find_one.assert_called_once_with(
        {"_id": user_id},
        {"settings": 1, "_id": 0},
    )


def test_get_settings_missing_user():
    """Return None when the requested account does not exist."""
    db = MagicMock()
    db.users.find_one.return_value = None

    assert get_settings(db, ObjectId()) is None


def test_get_settings_invalid_user_id():
    """Reject invalid identifiers before querying MongoDB."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        get_settings(db, "invalid-id")

    db.users.find_one.assert_not_called()


def test_get_settings_database_failure():
    """Translate MongoDB retrieval failures into application errors."""
    db = MagicMock()
    db.users.find_one.side_effect = PyMongoError("Connection failed")

    with pytest.raises(DataStoreError) as error:
        get_settings(db, ObjectId())

    assert isinstance(error.value.__cause__, PyMongoError)


@pytest.mark.parametrize("sensitivity", [0, 25, 50, 75, 100])
def test_update_microphone_sensitivity(sensitivity):
    """Accept valid sensitivity values including both boundaries."""
    db = MagicMock()
    user_id = ObjectId()

    expected = {
        "microphone_sensitivity": sensitivity,
        "preferred_input_method": "voice",
    }

    db.users.find_one_and_update.return_value = {"settings": expected}

    result = update_settings(
        db,
        user_id,
        {"microphone_sensitivity": sensitivity},
    )

    assert result == expected
    db.users.find_one_and_update.assert_called_once_with(
        {"_id": user_id},
        {"$set": {"settings.microphone_sensitivity": sensitivity}},
        projection={"settings": 1, "_id": 0},
        return_document=ReturnDocument.AFTER,
    )


@pytest.mark.parametrize("method", ["voice", "keyboard"])
def test_update_input_method(method):
    """Changing the input method preserves microphone sensitivity."""
    db = MagicMock()
    user_id = ObjectId()

    expected = {
        "microphone_sensitivity": 65,
        "preferred_input_method": method,
    }

    db.users.find_one_and_update.return_value = {"settings": expected}

    result = update_settings(
        db,
        user_id,
        {"preferred_input_method": method},
    )

    assert result == expected
    db.users.find_one_and_update.assert_called_once_with(
        {"_id": user_id},
        {"$set": {"settings.preferred_input_method": method}},
        projection={"settings": 1, "_id": 0},
        return_document=ReturnDocument.AFTER,
    )


def test_update_multiple_settings():
    """Update both supported preferences in a single operation."""
    db = MagicMock()
    user_id = ObjectId()

    patch = {
        "microphone_sensitivity": 85,
        "preferred_input_method": "keyboard",
    }

    db.users.find_one_and_update.return_value = {"settings": patch}

    result = update_settings(db, user_id, patch)

    assert result == patch
    db.users.find_one_and_update.assert_called_once_with(
        {"_id": user_id},
        {
            "$set": {
                "settings.microphone_sensitivity": 85,
                "settings.preferred_input_method": "keyboard",
            }
        },
        projection={"settings": 1, "_id": 0},
        return_document=ReturnDocument.AFTER,
    )


@pytest.mark.parametrize(
    "patch",
    [
        {},
        None,
        [],
        "invalid",
        {"microphone_sensitivity": -1},
        {"microphone_sensitivity": 101},
        {"microphone_sensitivity": 25.5},
        {"microphone_sensitivity": "50"},
        {"microphone_sensitivity": True},
        {"microphone_sensitivity": False},
        {"microphone_sensitivity": None},
        {"preferred_input_method": "controller"},
        {"preferred_input_method": ""},
        {"preferred_input_method": None},
        {"preferred_input_method": 123},
        {"unknown_field": "value"},
        {"password_hash": "unauthorized"},
        {"username": "different_user"},
        {"microphone_sensitivity": 40, "unknown_field": True},
    ],
)
def test_reject_invalid_settings(patch):
    """Reject invalid or unsupported preferences before writing."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        update_settings(db, ObjectId(), patch)

    db.users.find_one_and_update.assert_not_called()


def test_update_settings_invalid_user_id():
    """Reject invalid player identifiers before updating."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        update_settings(
            db,
            "invalid-id",
            {"microphone_sensitivity": 60},
        )

    db.users.find_one_and_update.assert_not_called()


def test_update_settings_missing_user():
    """Raise an error when updating a nonexistent player."""
    db = MagicMock()
    db.users.find_one_and_update.return_value = None

    with pytest.raises(UserNotFoundError):
        update_settings(
            db,
            ObjectId(),
            {"preferred_input_method": "keyboard"},
        )


def test_update_settings_database_failure():
    """Translate MongoDB update failures into application errors."""
    db = MagicMock()
    db.users.find_one_and_update.side_effect = PyMongoError("Database unavailable")

    with pytest.raises(DataStoreError) as error:
        update_settings(
            db,
            ObjectId(),
            {"microphone_sensitivity": 70},
        )

    assert isinstance(error.value.__cause__, PyMongoError)
