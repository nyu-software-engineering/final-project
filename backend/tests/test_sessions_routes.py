"""Tests for the /rooms HTTP routes."""

import pytest

from app.matchup import results
from app.matchup.algorithm import TOTAL_ROUNDS
from app.movies.source import TMDBError
from app.sessions import gameplay, manager

PLAYER = {"username": "movie_fan", "password": "example-password"}
NEW_ROOM = {"room_name": "Movie night", "genre_ids": [35], "name": "Host"}


def movie_details(tmdb_id):
    """Fake details for one movie."""
    return {"tmdb_id": tmdb_id, "title": f"Movie {tmdb_id}", "poster_url": None}


@pytest.fixture(autouse=True)
def fixture_fake_movies(monkeypatch):
    """Serve movie pools and details without TMDB."""
    monkeypatch.setattr(
        manager,
        "get_movie_pool",
        lambda genre_ids, count, exclude_ids=(): [
            {"tmdb_id": i} for i in range(1, count + 1)
        ],
    )
    monkeypatch.setattr(
        gameplay, "get_movies", lambda ids: [movie_details(i) for i in ids]
    )
    monkeypatch.setattr(results, "get_movie", movie_details)


def key_header(player_key):
    """The header that proves which player is asking."""
    return {"X-Player-Key": player_key}


@pytest.fixture(name="room")
def fixture_room(client):
    """Create a room and return the response body."""
    response = client.post("/rooms", json=NEW_ROOM)
    assert response.status_code == 201
    return response.get_json()


@pytest.fixture(name="started")
def fixture_started(client, room):
    """A started room with the host and Sam. Returns code and both keys."""
    code = room["room"]["join_code"]
    sam = client.post(f"/rooms/{code}/join", json={"name": "Sam"}).get_json()
    response = client.post(
        f"/rooms/{code}/start", headers=key_header(room["player_key"])
    )
    assert response.status_code == 200
    return {"code": code, "host_key": room["player_key"], "sam_key": sam["player_key"]}


def play_all(client, code, player_key):
    """Play all rounds through the routes, always keeping the current winner."""
    body = None
    for _ in range(TOTAL_ROUNDS):
        view = client.get(f"/rooms/{code}/matchup", headers=key_header(player_key))
        matchup = view.get_json()["matchup"]
        body = client.post(
            f"/rooms/{code}/vote",
            json={
                "movie_id": matchup["movies"][0]["tmdb_id"],
                "round": matchup["round"],
            },
            headers=key_header(player_key),
        ).get_json()
    return body


# --- Lobby -------------------------------------------------------------------


def test_create_room(room):
    """Creating a room returns the room, the host's id and their secret key."""
    details = room["room"]
    assert details["room_name"] == "Movie night"
    assert details["status"] == "lobby"
    assert details["host_id"] == room["participant_id"]
    assert details["total_rounds"] == TOTAL_ROUNDS
    assert len(details["join_code"]) == 6
    assert details["participants"][0]["name"] == "Host"
    assert room["player_key"]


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
    """Anyone with the code can see the room, but not anyone's key."""
    code = room["room"]["join_code"]
    response = client.get(f"/rooms/{code}")
    assert response.status_code == 200
    assert response.get_json()["room"]["join_code"] == code
    assert room["player_key"] not in response.get_data(as_text=True)


def test_room_details_unknown_code(client):
    """Unknown codes are a 404."""
    response = client.get("/rooms/NOPE99")
    assert response.status_code == 404
    assert response.get_json() == {"error": "No room has that code"}


def test_join_room(client, room):
    """Joining returns the updated room, the new player's id and key."""
    code = room["room"]["join_code"]
    response = client.post(f"/rooms/{code}/join", json={"name": "Sam"})
    assert response.status_code == 201
    body = response.get_json()
    names = [p["name"] for p in body["room"]["participants"]]
    assert names == ["Host", "Sam"]
    assert body["participant_id"] != room["participant_id"]
    assert body["player_key"] not in (None, room["player_key"])


def test_join_room_needs_name(client, room):
    """Joining without a name is a 400."""
    code = room["room"]["join_code"]
    assert client.post(f"/rooms/{code}/join", json={}).status_code == 400


def test_start_room(client, started):
    """The host's key starts the game."""
    response = client.get(f"/rooms/{started['code']}")
    assert response.get_json()["room"]["status"] == "playing"


def test_start_room_not_host(client, room):
    """A guest's key can't start the game."""
    code = room["room"]["join_code"]
    guest = client.post(f"/rooms/{code}/join", json={"name": "Sam"}).get_json()
    response = client.post(
        f"/rooms/{code}/start", headers=key_header(guest["player_key"])
    )
    assert response.status_code == 403


def test_start_room_without_key(client, room):
    """The host's public id isn't enough to start the game."""
    code = room["room"]["join_code"]
    response = client.post(
        f"/rooms/{code}/start", json={"participant_id": room["participant_id"]}
    )
    assert response.status_code == 403


def test_join_after_start_is_conflict(client, started):
    """Joining a game that already started is a 409."""
    response = client.post(f"/rooms/{started['code']}/join", json={"name": "Late"})
    assert response.status_code == 409


# --- Playing -----------------------------------------------------------------


def test_matchup(client, started):
    """A player gets their round number and two movies' details."""
    response = client.get(
        f"/rooms/{started['code']}/matchup", headers=key_header(started["sam_key"])
    )
    assert response.status_code == 200
    matchup = response.get_json()["matchup"]
    assert matchup["round"] == 1
    assert [m["title"] for m in matchup["movies"]] == ["Movie 1", "Movie 2"]


def test_matchup_without_key(client, started):
    """You need your key to see your matchup."""
    assert client.get(f"/rooms/{started['code']}/matchup").status_code == 403


def test_vote_returns_next_matchup_and_progress(client, started):
    """A vote returns the next round and updated progress."""
    response = client.post(
        f"/rooms/{started['code']}/vote",
        json={"movie_id": 2, "round": 1},
        headers=key_header(started["sam_key"]),
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["matchup"]["round"] == 2
    progress = {p["name"]: p["rounds_completed"] for p in body["room"]["participants"]}
    assert progress == {"Host": 0, "Sam": 1}


def test_vote_for_movie_not_shown(client, started):
    """Picking a movie that isn't on screen is a 400."""
    response = client.post(
        f"/rooms/{started['code']}/vote",
        json={"movie_id": 15, "round": 1},
        headers=key_header(started["sam_key"]),
    )
    assert response.status_code == 400
    assert response.get_json() == {"error": "Pick one of the two movies"}


def test_double_click_vote_is_conflict(client, started):
    """A second vote for the same round is a 409."""
    vote = {"movie_id": 1, "round": 1}
    headers = key_header(started["sam_key"])
    client.post(f"/rooms/{started['code']}/vote", json=vote, headers=headers)
    response = client.post(f"/rooms/{started['code']}/vote", json=vote, headers=headers)
    assert response.status_code == 409


# --- Final pick --------------------------------------------------------------


def test_full_game(client, started):
    """Everyone plays, the host picks, and everyone can see the final movie."""
    code = started["code"]
    host_headers = key_header(started["host_key"])

    assert client.get(f"/rooms/{code}/candidates").status_code == 409
    play_all(client, code, started["sam_key"])
    last = play_all(client, code, started["host_key"])
    assert last["room"]["status"] == "selecting"
    assert last["matchup"]["completed"] is True

    shortlist = client.get(f"/rooms/{code}/candidates").get_json()
    assert shortlist["candidates"][0]["vote_count"] == 2
    assert shortlist["candidates"][0]["selected_by"] == ["Host", "Sam"]

    assert client.get(f"/rooms/{code}/result").status_code == 409
    sam_try = client.post(
        f"/rooms/{code}/select",
        json={"movie_id": 1},
        headers=key_header(started["sam_key"]),
    )
    assert sam_try.status_code == 403

    picked = client.post(
        f"/rooms/{code}/select", json={"movie_id": 1}, headers=host_headers
    )
    assert picked.status_code == 200
    assert picked.get_json()["room"]["status"] == "done"
    assert picked.get_json()["room"]["final_movie_id"] == 1

    final = client.get(f"/rooms/{code}/result").get_json()["result"]
    assert final["winner"]["title"] == "Movie 1"
    assert final["vote_count"] == 2


def test_select_movie_not_on_shortlist(client, started):
    """The host can only pick a movie on the shortlist."""
    code = started["code"]
    play_all(client, code, started["sam_key"])
    play_all(client, code, started["host_key"])
    response = client.post(
        f"/rooms/{code}/select",
        json={"movie_id": 9},
        headers=key_header(started["host_key"]),
    )
    assert response.status_code == 400
