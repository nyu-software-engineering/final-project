"""Tests for the game engine HTTP interface."""

from app import create_app


def test_health_endpoint():
    """The health endpoint returns a successful response."""
    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "service": "game-engine",
    }
