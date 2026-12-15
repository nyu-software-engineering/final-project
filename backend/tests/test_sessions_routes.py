"""Tests for the /rooms HTTP routes."""

import pytest

from app.movies.source import TMDBError
from app.sessions import manager

PLAYER = {"username": "movie_fan", "password": "example-password"}
NEW_ROOM = {"room_name": "Movie night", "genre_ids": [35], "name": "Host"}


def fake_pool(genre_ids, count, exclude_ids=()):
    """Return ``count`` fake movies."""
    del genre_ids, exclude_ids
    return [{"tmdb_id": tmdb_id} for tmdb_id in range(1, count + 1)]


@pytest.fixture(autouse=True)
def fixture_fake_movies(monkeypatch):
    """Serve movie pools without TMDB."""
    monkeypatch.setattr(manager, "get_movie_pool", fake_pool)


@pytest.fixture(name="room")
def fixture_room(client):
    """Create a room and return the response body."""
    response = client.post("/rooms", json=NEW_ROOM)
    assert response.status_code == 201
    return response.get_json()


def test_create_room(room):
    """Creating a room returns the room and the host's participant id."""
    details = room["room"]
    assert details["room_name"] == "Movie night"
    assert details["status"] == "lobby"
    assert details["host_id"] == room["participant_id"]
    assert len(details["join_code"]) == 6
    assert details["participants"][0]["name"] == "Host"


def test_create_room_bad_input(client):
    """Missing fields come back as a 400 with a message."""
    response = client.post("/rooms", json={"room_name": "Movie night"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_room_without_json_body(client):
    """A request with no JSON body is a 400, not a crash."""
    response = client.post("/rooms", data="not json")
    assert response.status_code == 400


def test_create_room_when_tmdb_is_down(client, monkeypatch):
    """TMDB failures become a 502."""

    def broken(*args, **kwargs):
        raise TMDBError("timeout")

    monkeypatch.setattr(manager, "get_movie_pool", broken)
    response = client.post("/rooms", json=NEW_ROOM)
    assert response.status_code == 502


def test_create_room_signed_in_links_account(client):
    """A signed-in host's account is saved with their spot."""
    token = client.post("/auth/register", json=PLAYER).get_json()["token"]
    response = client.post(
        "/rooms", json=NEW_ROOM, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201
    code = response.get_json()["room"]["join_code"]
    with client.application.app_context():
        saved = manager.get_room(code)
    assert saved["participants"][0]["account_id"] is not None


def test_room_details(client, room):
    """Anyone with the code can see the room."""
    code = room["room"]["join_code"]
    response = client.get(f"/rooms/{code}")
    assert response.status_code == 200
    assert response.get_json()["room"]["join_code"] == code


def test_room_details_unknown_code(client):
    """Unknown codes are a 404."""
    response = client.get("/rooms/NOPE99")
    assert response.status_code == 404
    assert response.get_json() == {"error": "No room has that code"}


def test_join_room(client, room):
    """Joining returns the updated room and the new player's id."""
    code = room["room"]["join_code"]
    response = client.post(f"/rooms/{code}/join", json={"name": "Sam"})
    assert response.status_code == 201
    body = response.get_json()
    names = [p["name"] for p in body["room"]["participants"]]
    assert names == ["Host", "Sam"]
    assert body["participant_id"] != room["participant_id"]


def test_join_room_needs_name(client, room):
    """Joining without a name is a 400."""
    code = room["room"]["join_code"]
    assert client.post(f"/rooms/{code}/join", json={}).status_code == 400


def test_start_room(client, room):
    """The host can start the game."""
    code = room["room"]["join_code"]
    response = client.post(
        f"/rooms/{code}/start", json={"participant_id": room["participant_id"]}
    )
    assert response.status_code == 200
    assert response.get_json()["room"]["status"] == "playing"


def test_start_room_not_host(client, room):
    """Guests can't start the game."""
    code = room["room"]["join_code"]
    guest = client.post(f"/rooms/{code}/join", json={"name": "Sam"}).get_json()
    response = client.post(
        f"/rooms/{code}/start", json={"participant_id": guest["participant_id"]}
    )
    assert response.status_code == 403


def test_join_after_start_is_conflict(client, room):
    """Joining a game that already started is a 409."""
    code = room["room"]["join_code"]
    client.post(f"/rooms/{code}/start", json={"participant_id": room["participant_id"]})
    response = client.post(f"/rooms/{code}/join", json={"name": "Late"})
    assert response.status_code == 409
