"""Unit tests for MongoDB connection management."""

from unittest.mock import MagicMock, patch

import pytest
from pymongo.errors import ServerSelectionTimeoutError

from data.database import (
    close_client,
    create_client,
    get_database,
)
from data.errors import DatabaseConfigurationError, DataStoreError


@pytest.fixture(autouse=True)
def mongo_environment(monkeypatch):
    """Provide isolated database settings for testing."""
    settings = {
        "MONGO_HOST": "localhost",
        "MONGO_PORT": "27017",
        "MONGO_DB_NAME": "test_monkey_mayhem",
        "MONGO_USERNAME": "test_user",
        "MONGO_PASSWORD": "dummy_password",
    }

    for key, value in settings.items():
        monkeypatch.setenv(key, value)

    monkeypatch.setattr("data.database.load_dotenv", lambda: False)


def test_create_client_success():
    """Verify connection configuration and database ping."""
    with patch("data.database.MongoClient") as mock_client:
        client = create_client()

        mock_client.assert_called_once_with(
            host="localhost",
            port=27017,
            username="test_user",
            password="dummy_password",
            authSource="test_monkey_mayhem",
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=5000,
        )

        assert client is mock_client.return_value
        client.admin.command.assert_called_once_with("ping")


@pytest.mark.parametrize(
    "variable",
    [
        "MONGO_HOST",
        "MONGO_PORT",
        "MONGO_DB_NAME",
        "MONGO_USERNAME",
        "MONGO_PASSWORD",
    ],
)
def test_missing_configuration(monkeypatch, variable):
    """Reject missing database configuration."""
    monkeypatch.delenv(variable)

    with pytest.raises(DatabaseConfigurationError, match=variable):
        create_client()


@pytest.mark.parametrize("port", ["abc", "0", "-1", "65536"])
def test_invalid_port(monkeypatch, port):
    """Reject invalid MongoDB port numbers."""
    monkeypatch.setenv("MONGO_PORT", port)

    with pytest.raises(DatabaseConfigurationError):
        create_client()


def test_connection_failure():
    """Raise an application error and close a failed client."""
    with patch("data.database.MongoClient") as mock_client:
        client = mock_client.return_value

        client.admin.command.side_effect = ServerSelectionTimeoutError(
            "Database unavailable"
        )

        with pytest.raises(DataStoreError):
            create_client()

        client.close.assert_called_once()


def test_get_database():
    """Retrieve the configured application database."""
    client = MagicMock()

    database = get_database(client)

    client.__getitem__.assert_called_once_with("test_monkey_mayhem")
    assert database is client.__getitem__.return_value


def test_close_client():
    """Verify that the database client is closed."""
    client = MagicMock()

    close_client(client)

    client.close.assert_called_once()
