import mongomock
import pytest

from app import create_app


@pytest.fixture
def db():
    return mongomock.MongoClient()["poker_arena"]


@pytest.fixture
def client(db):
    test_client = create_app(db).test_client()
    with test_client.session_transaction() as session:
        session["user"] = "tester"
    return test_client
