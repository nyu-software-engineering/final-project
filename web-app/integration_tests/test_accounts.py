"""Exercise account and preference storage on a real MongoDB instance."""

import pytest

from data import database
from data.errors import DuplicateUserError, InvalidDataError
from data.indexes import ensure_indexes
from data.settings import get_settings, update_settings
from data.users import (
    create_user,
    get_auth_user_by_email,
    get_auth_user_by_username,
    get_user_by_id,
)


def test_indexes_are_repeatable(db):
    """Repeated initialization preserves the required indexes."""
    ensure_indexes(db)
    indexes = db.users.index_information()
    assert indexes["unique_username"]["unique"]
    assert indexes["unique_email"]["unique"]
    assert "user_completed_runs" in db.runs.index_information()


def test_account_lookups(db, player):
    """Only internal authentication lookups return the stored hash."""
    public = get_user_by_id(db, player)
    assert public["username"] == "Ada"
    assert "password_hash" not in public and "email" not in public
    account = get_auth_user_by_username(db, " ADA ")
    assert account["_id"] == player
    assert account["password_hash"] == "test-hash"
    assert get_auth_user_by_email(db, " ADA@EXAMPLE.COM ") == account


@pytest.mark.parametrize(
    "name,email",
    [(" ADA ", "new@example.com"), ("New", " ADA@example.com ")],
)
def test_duplicate_accounts(db, player, name, email):
    """Reject collisions on either normalized field."""
    with pytest.raises(DuplicateUserError):
        create_user(db, name, email, "other-hash")
    assert db.users.count_documents({}) == 1
    assert get_user_by_id(db, player)["username"] == "Ada"


def test_preferences(db, player):
    """Partial updates preserve other fields and other players."""
    other = create_user(db, "Bob", "bob@example.com", "test-hash")["_id"]
    defaults = {"preferred_input_method": "voice", "microphone_sensitivity": 50}
    assert get_settings(db, player) == defaults
    update_settings(db, player, {"microphone_sensitivity": 0})
    with pytest.raises(InvalidDataError):
        update_settings(db, player, {"microphone_sensitivity": 101})
    assert get_settings(db, player) == {**defaults, "microphone_sensitivity": 0}
    assert get_settings(db, other) == defaults


def test_recreation(db, player, mongo_stack):
    """Replace only the isolated database container and reconnect to its volume."""
    update_settings(db, player, {"preferred_input_method": "keyboard"})
    db.client.close()
    mongo_stack("--force-recreate")
    with database.create_client() as client:
        restored = database.get_database(client)
        assert get_user_by_id(restored, player)["username"] == "Ada"
        assert get_settings(restored, player)["preferred_input_method"] == "keyboard"
