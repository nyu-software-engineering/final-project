"""Check real authentication and connection errors without stopping the app."""

import socket

import pytest
from pymongo.errors import OperationFailure, ServerSelectionTimeoutError

from data import database
from data.errors import DataStoreError


@pytest.mark.usefixtures("db")
def test_bad_password(monkeypatch):
    """Verify MongoDB rejected the login specifically for authentication."""
    monkeypatch.setenv("MONGO_PASSWORD", "intentionally-wrong")
    with pytest.raises(DataStoreError) as failure:
        database.create_client()
    cause = failure.value.__cause__
    assert isinstance(cause, OperationFailure)
    assert cause.code == 18


@pytest.mark.usefixtures("db")
def test_unavailable_database(monkeypatch):
    """Reserve a local port without listening so the client cannot connect."""
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        monkeypatch.setenv("MONGO_PORT", str(reserved.getsockname()[1]))
        monkeypatch.setattr(database, "CONNECTION_TIMEOUT_MS", 750)
        with pytest.raises(DataStoreError) as failure:
            database.create_client()
    assert isinstance(failure.value.__cause__, ServerSelectionTimeoutError)
