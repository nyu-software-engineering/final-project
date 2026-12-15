"""Shared test setup. Being in the project root also lets tests import the app"""

import mongomock
import pytest

import database
from app import app


@pytest.fixture(name="fake_db")
def fixture_fake_db(monkeypatch):
    """Swap the real database for an in-memory fake"""
    fake = mongomock.MongoClient().farmgame
    monkeypatch.setattr(database, "get_db", lambda: fake)
    return fake


@pytest.fixture(name="client")
def fixture_client(fake_db):  # pylint: disable=unused-argument
    """A test client for the game API, backed by the fake database"""
    return app.test_client()
