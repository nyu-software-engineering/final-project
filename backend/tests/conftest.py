"""Shared Flask and MongoDB fixtures."""

import mongomock
import pytest

from app import create_app


@pytest.fixture(name="app")
def fixture_app():
    """Give each test a fresh application and in-memory database."""
    application = create_app({"TESTING": True, "MONGO_DBNAME": "test_popcorn"})
    application.extensions["mongo_client"] = mongomock.MongoClient()
    return application
