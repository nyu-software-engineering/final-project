"""Tests for the /movies HTTP routes."""

from app.movies import repository
from app.movies.source import TMDBError


def test_genres_route(client, monkeypatch):
    """GET /movies/genres returns the genre list."""
    monkeypatch.setattr(
        repository, "get_genres", lambda: [{"id": 27, "name": "Horror"}]
    )

    response = client.get("/movies/genres")

    assert response.status_code == 200
    assert response.get_json() == {"genres": [{"id": 27, "name": "Horror"}]}


def test_movie_route_found(client, monkeypatch):
    """GET /movies/<id> returns the movie."""
    monkeypatch.setattr(
        repository, "get_movie", lambda tmdb_id: {"tmdb_id": tmdb_id, "title": "Alien"}
    )

    response = client.get("/movies/348")

    assert response.status_code == 200
    assert response.get_json() == {"tmdb_id": 348, "title": "Alien"}


def test_movie_route_not_found(client, monkeypatch):
    """Unknown movies return 404."""
    monkeypatch.setattr(repository, "get_movie", lambda tmdb_id: None)

    response = client.get("/movies/999999")

    assert response.status_code == 404
    assert response.get_json() == {"error": "Movie not found"}


def test_tmdb_failure_returns_bad_gateway(client, monkeypatch):
    """A TMDB outage becomes a 502 with a readable error."""

    def broken():
        raise TMDBError("TMDB returned HTTP 503")

    monkeypatch.setattr(repository, "get_genres", broken)

    response = client.get("/movies/genres")

    assert response.status_code == 502
    assert "TMDB returned HTTP 503" in response.get_json()["error"]
