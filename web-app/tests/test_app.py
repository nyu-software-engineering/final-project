"""Tests for Flask startup and public routes."""

import pytest

from app import create_app


@pytest.fixture
def app():
    """Keep local environment settings out of route tests."""
    return create_app({"APP_ENV": "testing", "SECRET_KEY": "test"})


def test_health_check(app):
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_home_redirects_to_game_preview(app):
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 302
    assert response.location == "/static/game-preview.html"
    with client.get(response.location) as preview:
        assert preview.status_code == 200
        assert preview.mimetype == "text/html"


def test_environment_overrides_dotenv(monkeypatch):
    monkeypatch.setattr(
        "app.dotenv_values", lambda path: {"APP_ENV": "development", "SECRET_KEY": "local"}
    )
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "from-environment")
    app = create_app()
    assert app.secret_key == "from-environment"
    assert app.config["SESSION_COOKIE_SECURE"] is True


def test_factories_keep_configuration_separate(app):
    other = create_app({"APP_ENV": "production", "SECRET_KEY": "other"})
    assert other.secret_key == "other"
    assert app.secret_key == "test"
    assert app.config["SESSION_COOKIE_SECURE"] is False


@pytest.mark.parametrize("key", [None, "", "   "])
def test_production_requires_secret_key(key):
    with pytest.raises(ValueError, match="SECRET_KEY"):
        create_app({"APP_ENV": "production", "SECRET_KEY": key})


def test_unknown_environment_is_rejected():
    with pytest.raises(ValueError, match="APP_ENV"):
        create_app({"APP_ENV": "staging"})


def test_default_startup_without_env_file(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setattr("app.dotenv_values", lambda path: {})
    app = create_app()
    assert app.config["APP_ENV"] == "development"
    assert not app.testing
    assert not app.debug
    assert app.secret_key
    assert app.secret_key != create_app().secret_key


def test_dotenv_supplies_local_configuration(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setattr(
        "app.dotenv_values", lambda path: {"APP_ENV": "testing", "SECRET_KEY": "local"}
    )
    app = create_app()
    assert app.testing
    assert app.secret_key == "local"
