"""Tests for the multiplayer start page."""

import pytest

from app import api_client

GENRES = [{"id": 28, "name": "Action"}, {"id": 35, "name": "Comedy"}]


@pytest.fixture(name="genres_ok")
def fixture_genres_ok(monkeypatch):
    """Pretend the backend returns two genres."""
    monkeypatch.setattr(api_client, "get_genres", lambda: GENRES)


@pytest.fixture(name="genres_down")
def fixture_genres_down(monkeypatch):
    """Pretend the backend is unreachable."""

    def broken():
        raise api_client.BackendError("backend down")

    monkeypatch.setattr(api_client, "get_genres", broken)


@pytest.mark.usefixtures("genres_ok")
def test_start_page_lists_genres(client):
    """Every genre from the backend shows up as a checkbox."""
    response = client.get("/multi/start")
    assert response.status_code == 200
    assert b"Party room name" in response.data
    assert b'value="28"' in response.data
    assert b"Comedy" in response.data


@pytest.mark.usefixtures("genres_down")
def test_start_page_when_backend_is_down(client):
    """The page still loads and explains the problem."""
    response = client.get("/multi/start")
    assert response.status_code == 200
    assert b"load genres" in response.data


@pytest.mark.usefixtures("genres_ok")
def test_room_name_is_required(client):
    """Submitting without a room name shows an error."""
    response = client.post("/multi/start", data={"room_name": " ", "genres": "28"})
    assert b"Give your party room a name." in response.data


@pytest.mark.usefixtures("genres_ok")
def test_genre_is_required_and_name_is_kept(client):
    """Submitting without a genre shows an error and keeps the typed name."""
    response = client.post("/multi/start", data={"room_name": "Movie night"})
    assert b"Pick at least one genre." in response.data
    assert b'value="Movie night"' in response.data


@pytest.mark.usefixtures("genres_ok")
def test_valid_submission_shows_room(client):
    """A valid form shows the room name and the picked genres."""
    response = client.post(
        "/multi/start", data={"room_name": "Movie night", "genres": ["35"]}
    )
    assert b"<h1>Movie night</h1>" in response.data
    assert b"Genres: Comedy" in response.data


@pytest.mark.usefixtures("genres_ok")
def test_page_has_shared_nav(client):
    """The page uses base.html's nav with Home and Profile links."""
    response = client.get("/multi/start")
    assert b'<a href="/">' in response.data
    assert b'href="/profile"' in response.data
    assert b"css/style.css" in response.data
