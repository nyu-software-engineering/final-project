"""Player settings requests through the Flask API and settings repository."""

from unittest.mock import MagicMock

from bson import ObjectId
import pytest

from app import create_app

PLAYER = ObjectId()
SETTINGS = {"preferred_input_method": "keyboard", "microphone_sensitivity": 0}


@pytest.fixture(name="store")
def fake_store(monkeypatch):
    """Intercept database calls without replacing settings validation."""
    database = MagicMock()
    monkeypatch.setattr("preferences.get_db", lambda: database)
    return database


@pytest.fixture(name="browser")
def signed_in_client():
    """Sign in as the same player for each isolated test."""
    client = create_app({"APP_ENV": "testing", "SECRET_KEY": "test"}).test_client()
    with client.session_transaction() as state:
        state["user_id"] = str(PLAYER)
    return client


def test_load_preferences(browser, store):
    """Scope the lookup to the session and prevent shared caching."""
    store.users.find_one.return_value = {"settings": SETTINGS}
    response = browser.get("/api/preferences")
    assert response.json == SETTINGS
    assert response.cache_control.no_store
    assert store.users.find_one.call_args.args[0] == {"_id": PLAYER}


@pytest.mark.parametrize("method", ["PUT", "PATCH"])
def test_save_preference(browser, store, method):
    """A sensitivity of zero is valid and leaves other settings intact."""
    store.users.find_one_and_update.return_value = {"settings": SETTINGS}
    response = browser.open(
        "/api/preferences", method=method, json={"microphone_sensitivity": 0}
    )
    assert response.json == SETTINGS
    assert store.users.find_one_and_update.call_args.args == (
        {"_id": PLAYER},
        {"$set": {"settings.microphone_sensitivity": 0}},
    )


@pytest.mark.parametrize(
    "changes",
    [
        {},
        [],
        {"user_id": "x"},
        {"preferred_input_method": "mouse"},
        {"microphone_sensitivity": True},
        {"microphone_sensitivity": 101},
    ],
)
def test_invalid_update(browser, store, changes):
    """Reject unsupported fields, types and values before writing."""
    assert browser.put("/api/preferences", json=changes).status_code == 400
    store.users.find_one_and_update.assert_not_called()


def test_missing_user(browser, store):
    """A deleted account does not have settings."""
    store.users.find_one.return_value = None
    assert browser.get("/api/preferences").status_code == 404


def test_require_json_and_login(browser, store):
    """Block form submissions and anonymous access."""
    assert browser.put("/api/preferences", data=SETTINGS).status_code == 415
    guest = browser.application.test_client()
    assert guest.get("/api/preferences").status_code == 401
    assert guest.patch("/api/preferences", json=SETTINGS).status_code == 401
    assert not store.mock_calls
