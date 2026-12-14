import pytest

from app import create_app


@pytest.fixture(name="app")
def make_app():
    return create_app({"TESTING": True})


@pytest.fixture(name="client")
def make_client(app):
    return app.test_client()
