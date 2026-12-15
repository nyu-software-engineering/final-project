"""Exercise the Flask database boundary without a live MongoDB server."""

from unittest.mock import MagicMock

import pytest
from pymongo.errors import ConnectionFailure

import mongo
from app import create_app
from data.errors import (
    DatabaseConfigurationError,
    DataStoreError,
    DuplicateUserError,
    InvalidDataError,
    UserNotFoundError,
)


@pytest.fixture
def app():
    return create_app({"APP_ENV": "testing"})


@pytest.fixture
def connect(monkeypatch):
    factory = MagicMock()
    monkeypatch.setenv("MONGO_DB_NAME", "test_db")
    monkeypatch.setattr(mongo.database, "create_client", factory)
    return factory


def test_health_does_not_open_database(connect, app):
    assert app.test_client().get("/health").status_code == 200
    connect.assert_not_called()


def test_requests_share_indexes_and_pool_but_check_every_ping(app, connect):
    client = app.test_client()
    db = connect.return_value["test_db"]
    assert client.get("/ready").get_json() == {"status": "ok"}
    assert client.get("/ready").status_code == 200
    connect.assert_called_once_with()
    assert db.users.create_index.call_count == 2
    db.runs.create_index.assert_called_once()
    assert db.command.call_count == 2
    db.command.assert_called_with("ping")
    connect.return_value.close.assert_not_called()


def test_each_app_owns_its_pool(app, connect):
    connect.side_effect = [MagicMock(), MagicMock()]
    with app.app_context():
        first = mongo.get_db()
    with create_app({"APP_ENV": "testing"}).app_context():
        assert mongo.get_db() is not first


def test_index_failure_closes_client_and_allows_retry(app, connect):
    failed = MagicMock()
    failed["test_db"].users.create_index.side_effect = ConnectionFailure("offline")
    connect.side_effect = [failed, MagicMock()]
    client = app.test_client()
    assert client.get("/ready").status_code == 503
    failed.close.assert_called_once_with()
    assert client.get("/ready").status_code == 200


def test_readiness_detects_outage_after_startup(app, connect):
    client = app.test_client()
    assert client.get("/ready").status_code == 200
    connect.return_value["test_db"].command.side_effect = ConnectionFailure("private")
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.get_json() == {"error": "Database unavailable."}
    assert client.get("/health").status_code == 200


@pytest.mark.parametrize(
    "error, status",
    [
        (DatabaseConfigurationError, 503),
        (DataStoreError, 503),
        (InvalidDataError, 400),
        (DuplicateUserError, 409),
        (UserNotFoundError, 404),
    ],
)
def test_error_responses_hide_internal_details(app, error, status, caplog):
    @app.get("/operation")
    def operation():
        raise error("sensitive details")

    response = app.test_client().get("/operation")
    assert response.status_code == status
    assert response.get_json()["error"]
    assert "sensitive details" not in response.get_data(as_text=True)
    assert "sensitive details" not in caplog.text
