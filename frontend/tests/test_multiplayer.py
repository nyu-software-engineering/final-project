"""Tests for the multiplayer pages: start, lobby, join and start game."""

import pytest

from app import api_client

GENRES = [{"id": 28, "name": "Action"}, {"id": 35, "name": "Comedy"}]
NEW_ROOM = {"room_name": "Movie night", "host_name": "Alex", "genres": ["35"]}


class FakeRooms:
    """Stands in for the backend's /rooms routes during tests."""

    def __init__(self):
        self.rooms = {}
        self.count = 0

    def _new_id(self):
        self.count += 1
        return f"p{self.count}"

    def create_room(self, room_name, genre_ids, host_name):
        """Same as api_client.create_room."""
        host_id = self._new_id()
        room = {
            "join_code": "K7Q2MX",
            "room_name": room_name,
            "genre_ids": genre_ids,
            "status": "lobby",
            "host_id": host_id,
            "participants": [{"id": host_id, "name": host_name, "is_host": True}],
        }
        self.rooms[room["join_code"]] = room
        return room, host_id, f"key-{host_id}"

    def get_room(self, join_code):
        """Same as api_client.get_room."""
        try:
            return self.rooms[join_code.upper()]
        except KeyError:
            raise api_client.RoomNotFound("missing", status_code=404) from None

    def join_room(self, join_code, name):
        """Same as api_client.join_room."""
        room = self.get_room(join_code)
        if room["status"] != "lobby":
            raise api_client.RoomClosed("started", status_code=409)
        player_id = self._new_id()
        room["participants"].append({"id": player_id, "name": name, "is_host": False})
        return room, player_id, f"key-{player_id}"

    def start_room(self, join_code, player_key):
        """Same as api_client.start_room."""
        room = self.get_room(join_code)
        if room["status"] != "lobby":
            raise api_client.RoomClosed("started", status_code=409)
        if player_key != f"key-{room['host_id']}":
            raise api_client.RoomError("bad key", status_code=403)
        room["status"] = "playing"
        return room


@pytest.fixture(name="rooms", autouse=True)
def fixture_rooms(monkeypatch):
    """Serve genres and rooms without a backend."""
    fake = FakeRooms()
    monkeypatch.setattr(api_client, "get_genres", lambda: GENRES)
    for name in ("create_room", "get_room", "join_room", "start_room"):
        monkeypatch.setattr(api_client, name, getattr(fake, name))
    return fake


@pytest.fixture(name="room_code")
def fixture_room_code(client):
    """Create a room as the host (``client``) and return its join code."""
    response = client.post("/multi/start", data=NEW_ROOM)
    assert response.status_code == 302
    return response.headers["Location"].rsplit("/", 1)[-1]


@pytest.fixture(name="guest")
def fixture_guest(app):
    """A second browser that hasn't joined any room."""
    return app.test_client()


def _raise(error):
    """Return a function that raises ``error`` whatever it's called with."""

    def raiser(*args, **kwargs):
        raise error

    return raiser


# --- Start page --------------------------------------------------------------


def test_start_page_lists_genres(client):
    """Every genre from the backend shows up as a checkbox."""
    response = client.get("/multi/start")
    assert response.status_code == 200
    assert b"Party room name" in response.data
    assert b"Your name" in response.data
    assert b'value="28"' in response.data
    assert b"Comedy" in response.data


def test_start_page_when_backend_is_down(client, monkeypatch):
    """The page still loads and explains the problem."""
    monkeypatch.setattr(
        api_client, "get_genres", _raise(api_client.BackendError("down"))
    )
    response = client.get("/multi/start")
    assert response.status_code == 200
    assert b"load genres" in response.data


def test_room_name_is_required(client):
    """Submitting without a room name shows an error."""
    response = client.post("/multi/start", data={**NEW_ROOM, "room_name": " "})
    assert b"Give your party room a name." in response.data


def test_host_name_is_required(client):
    """Submitting without the host's name shows an error."""
    response = client.post("/multi/start", data={**NEW_ROOM, "host_name": ""})
    assert b"Enter your name" in response.data


def test_genre_is_required_and_typing_is_kept(client):
    """Submitting without a genre shows an error and keeps what was typed."""
    response = client.post(
        "/multi/start", data={"room_name": "Movie night", "host_name": "Alex"}
    )
    assert b"Pick at least one genre." in response.data
    assert b'value="Movie night"' in response.data
    assert b'value="Alex"' in response.data


def test_creating_a_room_goes_to_lobby(client, room_code):
    """A valid form makes a room and this browser becomes its host."""
    assert room_code == "K7Q2MX"
    with client.session_transaction() as sess:
        assert sess["players"] == {"K7Q2MX": "p1"}
        assert sess["player_keys"] == {"K7Q2MX": "key-p1"}


def test_create_shows_backend_reason(client, monkeypatch):
    """If the backend refuses (e.g. too few movies), its reason is shown."""
    refusal = api_client.RoomError("x", status_code=400, message="Not enough movies")
    monkeypatch.setattr(api_client, "create_room", _raise(refusal))
    response = client.post("/multi/start", data=NEW_ROOM)
    assert b"Not enough movies" in response.data


def test_create_when_backend_is_down(client, monkeypatch):
    """If the backend can't be reached, a general message is shown."""
    monkeypatch.setattr(
        api_client, "create_room", _raise(api_client.BackendError("down"))
    )
    response = client.post("/multi/start", data=NEW_ROOM)
    assert b"Something went wrong" in response.data
    assert b'value="Movie night"' in response.data


def test_page_has_shared_nav(client):
    """The page uses base.html's nav with Home and Profile links."""
    response = client.get("/multi/start")
    assert b'<a href="/">' in response.data
    assert b'href="/profile"' in response.data
    assert b"css/style.css" in response.data


# --- Lobby -------------------------------------------------------------------


def test_host_lobby_shows_link_players_and_start(client, room_code):
    """The host sees the room name, share link, players and Start button."""
    response = client.get(f"/multi/{room_code}")
    assert response.status_code == 200
    assert b"<h1>Movie night</h1>" in response.data
    assert f"/multi/{room_code}/join".encode() in response.data
    assert b"Copy link" in response.data
    assert b"Alex (host)" in response.data
    assert b"Start game" in response.data
    assert b'http-equiv="refresh"' in response.data


def test_lobby_unknown_code_is_404(client):
    """A made-up code shows the not-found page."""
    response = client.get("/multi/NOPE99")
    assert response.status_code == 404
    assert b"No room has that code" in response.data


def test_lobby_sends_strangers_to_join(guest, room_code):
    """People who haven't joined are sent to the join page."""
    response = guest.get(f"/multi/{room_code}")
    assert response.headers["Location"].endswith(f"/multi/{room_code}/join")


def test_guest_lobby_waits_for_host(guest, room_code):
    """After joining, guests see the players but no Start button."""
    guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    response = guest.get(f"/multi/{room_code}")
    assert b"Sam" in response.data
    assert b"Start game" not in response.data
    assert b"Waiting for the host" in response.data


# --- Join page ---------------------------------------------------------------


def test_join_page_shows_room(guest, room_code):
    """The join page names the room and asks for a name."""
    response = guest.get(f"/multi/{room_code}/join")
    assert response.status_code == 200
    assert b"Join Movie night" in response.data
    assert b"1 already here" in response.data


def test_join_code_is_not_case_sensitive(guest, room_code):
    """A lowercase code in the link still finds the room."""
    assert guest.get(f"/multi/{room_code.lower()}/join").status_code == 200


def test_join_unknown_code_is_404(guest):
    """A made-up code shows the not-found page."""
    assert guest.get("/multi/NOPE99/join").status_code == 404


def test_join_requires_name(guest, room_code):
    """Joining without a name shows an error."""
    response = guest.post(f"/multi/{room_code}/join", data={"name": "  "})
    assert b"Enter your name" in response.data


def test_joining_goes_to_lobby(guest, room_code, rooms):
    """Joining adds the player and opens the lobby."""
    response = guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    assert response.headers["Location"].endswith(f"/multi/{room_code}")
    names = [p["name"] for p in rooms.rooms[room_code]["participants"]]
    assert names == ["Alex", "Sam"]
    with guest.session_transaction() as sess:
        assert sess["players"] == {room_code: "p2"}
        assert sess["player_keys"] == {room_code: "key-p2"}


def test_host_opening_join_link_goes_to_lobby(client, room_code):
    """Someone already in the room skips the join form."""
    response = client.get(f"/multi/{room_code}/join")
    assert response.headers["Location"].endswith(f"/multi/{room_code}")


def test_join_after_game_started(client, guest, room_code):
    """Once the game starts, the join page says so and has no form."""
    client.post(f"/multi/{room_code}/start")
    response = guest.get(f"/multi/{room_code}/join")
    assert b"already started" in response.data
    assert b"Join room</button>" not in response.data


def test_join_loses_race_with_start(guest, room_code, monkeypatch):
    """If the game starts while someone is joining, they get a message."""
    monkeypatch.setattr(
        api_client, "join_room", _raise(api_client.RoomClosed("x", status_code=409))
    )
    response = guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    assert b"already started" in response.data


def test_join_shows_backend_reason(guest, room_code, monkeypatch):
    """Other refusals show the backend's reason."""
    refusal = api_client.RoomError("x", status_code=400, message="Name too long")
    monkeypatch.setattr(api_client, "join_room", _raise(refusal))
    response = guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    assert b"Name too long" in response.data


def test_join_when_backend_is_down(guest, room_code, monkeypatch):
    """If the backend can't be reached, a general message is shown."""
    monkeypatch.setattr(
        api_client, "join_room", _raise(api_client.BackendError("down"))
    )
    response = guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    assert b"Something went wrong" in response.data
    assert b'value="Sam"' in response.data


# --- Start game --------------------------------------------------------------


def test_host_starts_game(client, room_code):
    """The host's Start button starts the game."""
    response = client.post(f"/multi/{room_code}/start")
    assert response.headers["Location"].endswith(f"/multi/{room_code}")

    lobby = client.get(f"/multi/{room_code}")
    assert b"The game has started!" in lobby.data
    assert b"Start game" not in lobby.data
    assert b'http-equiv="refresh"' not in lobby.data


def test_double_click_start_is_harmless(client, room_code):
    """Pressing Start twice just shows the started lobby."""
    client.post(f"/multi/{room_code}/start")
    response = client.post(f"/multi/{room_code}/start")
    assert response.status_code == 302


def test_guest_cannot_start_game(guest, room_code):
    """Only the host can start the game."""
    guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    assert guest.post(f"/multi/{room_code}/start").status_code == 403


def test_start_without_saved_key_is_refused(client, room_code, rooms):
    """If this browser lost its player key, the backend refuses to start."""
    with client.session_transaction() as sess:
        sess["player_keys"] = {}
    assert client.post(f"/multi/{room_code}/start").status_code == 403
    assert rooms.rooms[room_code]["status"] == "lobby"


def test_start_unknown_code_is_404(client):
    """Starting a made-up room shows the not-found page."""
    assert client.post("/multi/NOPE99/start").status_code == 404


# --- Waiting page ------------------------------------------------------------


@pytest.fixture(name="playing_room")
def fixture_playing_room(client, guest, room_code, rooms):
    """A started room: host Alex finished, guest Sam on round 12 of 20."""
    guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    client.post(f"/multi/{room_code}/start")
    room = rooms.rooms[room_code]
    room["total_rounds"] = 20
    alex, sam = room["participants"]
    alex.update(finished=True, rounds_completed=20)
    sam.update(finished=False, rounds_completed=12)
    return room


def test_waiting_shows_everyones_progress(client, playing_room):
    """A finished player sees who's done and how far others have got."""
    response = client.get(f"/multi/{playing_room['join_code']}/waiting")
    assert response.status_code == 200
    assert b"You're done!" in response.data
    assert b"Waiting on 1 more person to finish." in response.data
    assert b"Alex (you) \xc2\xb7 host" in response.data
    assert b"Done \xe2\x9c\x93" in response.data
    assert b'<progress value="12" max="20"' in response.data
    assert b"12 of 20 rounds" in response.data
    assert b'http-equiv="refresh"' in response.data


def test_waiting_for_someone_still_playing(guest, playing_room):
    """A player who hasn't finished sees that they're still picking."""
    response = guest.get(f"/multi/{playing_room['join_code']}/waiting")
    assert b"Still picking" in response.data
    assert b"Sam (you)" in response.data


def test_waiting_counts_people(client, playing_room):
    """The count says "people" when more than one is still playing."""
    playing_room["participants"][0]["finished"] = False
    response = client.get(f"/multi/{playing_room['join_code']}/waiting")
    assert b"Waiting on 2 more people to finish." in response.data


def test_waiting_when_everyone_is_done(client, playing_room):
    """Once the room moves on, the page says so and stops refreshing."""
    playing_room["status"] = "selecting"
    response = client.get(f"/multi/{playing_room['join_code']}/waiting")
    assert b"Everyone's done!" in response.data
    assert b"host is choosing" in response.data
    assert b'http-equiv="refresh"' not in response.data


def test_waiting_without_progress_fields(client, guest, room_code):
    """Before the backend sends progress, everyone shows 0 rounds."""
    guest.post(f"/multi/{room_code}/join", data={"name": "Sam"})
    client.post(f"/multi/{room_code}/start")
    response = client.get(f"/multi/{room_code}/waiting")
    assert b"0 of 20 rounds" in response.data
    assert b"Waiting on 2 more people" in response.data


def test_waiting_progress_never_goes_past_total(client, playing_room):
    """A bad round count from the backend can't overflow the bar."""
    playing_room["participants"][1]["rounds_completed"] = 99
    response = client.get(f"/multi/{playing_room['join_code']}/waiting")
    assert b"20 of 20 rounds" in response.data


def test_waiting_before_start_goes_to_lobby(client, room_code):
    """If the game hasn't started, the waiting page sends you to the lobby."""
    response = client.get(f"/multi/{room_code}/waiting")
    assert response.headers["Location"].endswith(f"/multi/{room_code}")


def test_waiting_sends_strangers_to_join(guest, room_code):
    """People who aren't in the room are sent to the join page."""
    response = guest.get(f"/multi/{room_code}/waiting")
    assert response.headers["Location"].endswith(f"/multi/{room_code}/join")


def test_waiting_unknown_code_is_404(client):
    """A made-up code shows the not-found page."""
    assert client.get("/multi/NOPE99/waiting").status_code == 404
