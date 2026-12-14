"""Tests for the /profile HTTP routes."""

import pytest

from app.movies.source import TMDBError
from app.profile import routes

PLAYER = {"username": "movie_fan", "password": "example-password"}


def fake_movie(tmdb_id):
    """Build a movie in the app's shape."""
    return {"tmdb_id": tmdb_id, "title": f"Movie {tmdb_id}"}


@pytest.fixture(autouse=True)
def fixture_fake_movies(monkeypatch):
    """Serve movies without TMDB; id 404 is unknown."""
    monkeypatch.setattr(
        routes,
        "get_movie",
        lambda tmdb_id: None if tmdb_id == 404 else fake_movie(tmdb_id),
    )
    monkeypatch.setattr(
        routes, "get_movies", lambda ids: [fake_movie(tmdb_id) for tmdb_id in ids]
    )


@pytest.fixture(name="headers")
def fixture_headers(client):
    """Register a user and return their bearer auth header."""
    response = client.post("/auth/register", json=PLAYER)
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.get_json()['token']}"}


@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/profile"),
        ("post", "/profile/watched/348"),
        ("delete", "/profile/watched/348"),
    ],
)
def test_routes_require_sign_in(client, method, path):
    """Every profile route rejects requests without a token."""
    response = getattr(client, method)(path)

    assert response.status_code == 401
    assert response.get_json() == {"error": "Sign in required"}


def test_empty_profile(client, headers):
    """A new account has no watched movies."""
    response = client.get("/profile", headers=headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["account"]["username"] == "movie_fan"
    assert body["watched"] == []
    assert body["watched_count"] == 0


def test_add_and_list_watched(client, headers):
    """Watched movies show up on the profile."""
    response = client.post("/profile/watched/348", headers=headers)
    assert response.status_code == 201
    assert response.get_json() == {"watched": fake_movie(348)}

    body = client.get("/profile", headers=headers).get_json()
    assert body["watched"] == [fake_movie(348)]
    assert body["watched_count"] == 1


def test_add_unknown_movie(client, headers):
    """Movies TMDB doesn't know can't be marked watched."""
    response = client.post("/profile/watched/404", headers=headers)

    assert response.status_code == 404
    assert client.get("/profile", headers=headers).get_json()["watched_count"] == 0


def test_remove_watched(client, headers):
    """Removing a watched movie takes it off the profile."""
    client.post("/profile/watched/348", headers=headers)

    response = client.delete("/profile/watched/348", headers=headers)

    assert response.status_code == 204
    assert client.get("/profile", headers=headers).get_json()["watched"] == []


def test_remove_movie_not_watched(client, headers):
    """Removing a movie that isn't on the list returns 404."""
    response = client.delete("/profile/watched/348", headers=headers)

    assert response.status_code == 404


def test_tmdb_failure_returns_bad_gateway(client, headers, monkeypatch):
    """A TMDB outage becomes a 502."""

    def broken(_tmdb_id):
        raise TMDBError("TMDB returned HTTP 503")

    monkeypatch.setattr(routes, "get_movie", broken)

    response = client.post("/profile/watched/348", headers=headers)

    assert response.status_code == 502
