"""Tests for the singleplayer /sessions routes."""

import pytest

from app.matchup import results
from app.sessions import gameplay, single


def fake_movie(tmdb_id):
    """made-up movie to stand in for TMDB's answer"""
    return {"tmdb_id": tmdb_id, "title": f"Movie {tmdb_id}", "poster_url": None}


@pytest.fixture(autouse=True)
def no_tmdb(monkeypatch):
    """replace every TMDB-backed lookup with an in-memory fake"""
    monkeypatch.setattr(
        single,
        "get_movie_pool",
        lambda genre_ids, count, exclude_ids=(): [
            {"tmdb_id": n} for n in range(1, count + 1)
        ],
    )
    monkeypatch.setattr(
        gameplay, "get_movies", lambda ids: [fake_movie(i) for i in ids]
    )
    monkeypatch.setattr(results, "get_movie", fake_movie)


def test_create_session(client):
    """starting a game returns the first matchup"""
    response = client.post("/sessions", json={"genre_ids": [35]})
    assert response.status_code == 201
    body = response.get_json()
    assert body["mode"] == "single"
    assert body["completed"] is False
    assert len(body["matchup"]["movies"]) == 2


def test_get_session_returns_same_matchup(client):
    """fetching a session again (a page refresh) shows the same game"""
    created = client.post("/sessions", json={"genre_ids": [35]}).get_json()
    response = client.get(f"/sessions/{created['session_id']}")
    assert response.status_code == 200
    assert response.get_json() == created


def test_get_unknown_session(client):
    """an id that doesn't exist gives a 404 with an error message"""
    response = client.get("/sessions/does-not-exist")
    assert response.status_code == 404
    assert "error" in response.get_json()
