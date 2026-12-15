"""Tests for multiplayer room logic."""

from unittest.mock import Mock

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.db import get_db
from app.matchup.algorithm import TOTAL_ROUNDS
from app.sessions import manager

ACCOUNT_ID = str(ObjectId())


def fake_pool(genre_ids, count, exclude_ids=()):
    """Return ``count`` fake movies, skipping excluded ids."""
    del genre_ids
    ids = [tmdb_id for tmdb_id in range(1, 100) if tmdb_id not in exclude_ids]
    return [{"tmdb_id": tmdb_id} for tmdb_id in ids[:count]]


@pytest.fixture(autouse=True)
def fixture_context(app, monkeypatch):
    """Run every test inside the app with fake movies."""
    monkeypatch.setattr(manager, "get_movie_pool", fake_pool)
    with app.app_context():
        yield


def make_room(account_id=None):
    """Create a room with sensible defaults."""
    return manager.create_room("Movie night", [35], "Host", account_id=account_id)


def test_pool_size_matches_jades_rounds():
    """A room gets one more movie than the number of rounds."""
    assert manager.POOL_SIZE == TOTAL_ROUNDS + 1


def test_create_room_saves_room_and_host():
    """A new room is in the lobby with the host as its only player."""
    room, host_id = make_room()

    saved = get_db().sessions.find_one({"join_code": room["join_code"]})
    assert saved["mode"] == "multi"
    assert saved["status"] == "lobby"
    assert saved["room_name"] == "Movie night"
    assert saved["genre_ids"] == [35]
    assert len(saved["movie_ids"]) == manager.POOL_SIZE
    assert saved["host_id"] == host_id
    assert [p["name"] for p in saved["participants"]] == ["Host"]
    assert saved["participants"][0]["is_host"] is True


def test_join_code_looks_right():
    """Join codes are 6 characters from the easy-to-read alphabet."""
    room, _ = make_room()
    code = room["join_code"]
    assert len(code) == manager.JOIN_CODE_LENGTH
    assert all(letter in manager.JOIN_CODE_ALPHABET for letter in code)


def test_create_room_trims_names():
    """Extra spaces around names are removed."""
    room, _ = manager.create_room("  Movie night ", ["35"], " Host ")
    assert room["room_name"] == "Movie night"
    assert room["participants"][0]["name"] == "Host"
    assert room["genre_ids"] == [35]


@pytest.mark.parametrize(
    "room_name, genre_ids, host_name, message",
    [
        ("", [35], "Host", "Room name is required"),
        ("x" * 41, [35], "Host", "40 characters"),
        ("Movie night", [], "Host", "Pick at least one genre"),
        ("Movie night", "35", "Host", "Pick at least one genre"),
        ("Movie night", ["action"], "Host", "must be numbers"),
        ("Movie night", [35], None, "Your name is required"),
    ],
)
def test_create_room_rejects_bad_input(room_name, genre_ids, host_name, message):
    """Missing or invalid fields raise a RoomError with a clear message."""
    with pytest.raises(manager.RoomError, match=message):
        manager.create_room(room_name, genre_ids, host_name)


def test_create_room_needs_enough_movies(monkeypatch):
    """A room can't be made if the genres return fewer than 2 movies."""
    monkeypatch.setattr(manager, "get_movie_pool", lambda *a, **k: [{"tmdb_id": 1}])
    with pytest.raises(manager.RoomError, match="Not enough movies"):
        make_room()


def test_create_room_retries_taken_join_code(monkeypatch):
    """If a join code is already used, a new one is picked."""
    codes = iter(["AAAAAA", "AAAAAA", "BBBBBB"])
    monkeypatch.setattr(manager, "_new_join_code", lambda: next(codes))

    first, _ = make_room()
    second, _ = make_room()

    assert first["join_code"] == "AAAAAA"
    assert second["join_code"] == "BBBBBB"


def test_create_room_raises_other_database_errors(monkeypatch):
    """Only duplicate join codes are retried."""
    sessions = Mock()
    sessions.insert_one.side_effect = RuntimeError("database down")
    monkeypatch.setattr(manager, "get_db", lambda: Mock(sessions=sessions))
    with pytest.raises(RuntimeError):
        make_room()


def test_signed_in_host_skips_watched_and_marks_seen(monkeypatch):
    """Watched movies are left out, and the pool is saved to history."""
    monkeypatch.setattr(manager, "get_excluded_ids", lambda account_id: [1, 2])
    seen = []
    monkeypatch.setattr(manager, "mark_seen", lambda a, ids: seen.append((a, ids)))

    room, _ = make_room(account_id=ACCOUNT_ID)

    assert 1 not in room["movie_ids"] and 2 not in room["movie_ids"]
    assert seen == [(ACCOUNT_ID, room["movie_ids"])]
    assert room["participants"][0]["account_id"] == ACCOUNT_ID


def test_get_room_is_case_insensitive():
    """Codes typed in lowercase still find the room."""
    room, _ = make_room()
    assert manager.get_room(room["join_code"].lower())["_id"] == room["_id"]


def test_get_room_unknown_code():
    """Unknown codes raise RoomNotFound."""
    with pytest.raises(manager.RoomNotFound):
        manager.get_room("NOPE99")


def test_join_room_adds_player():
    """Joining adds a new non-host player."""
    room, _ = make_room()
    updated, player_id = manager.join_room(room["join_code"], "Sam")

    names = [p["name"] for p in updated["participants"]]
    assert names == ["Host", "Sam"]
    sam = updated["participants"][1]
    assert sam["id"] == player_id
    assert sam["is_host"] is False
    assert sam["finished"] is False


def test_join_room_requires_name():
    """Players need a name to join."""
    room, _ = make_room()
    with pytest.raises(manager.RoomError, match="Your name is required"):
        manager.join_room(room["join_code"], "  ")


def test_join_room_after_start_is_closed():
    """No one can join once the game has started."""
    room, host_id = make_room()
    manager.start_room(room["join_code"], host_id)
    with pytest.raises(manager.RoomClosed):
        manager.join_room(room["join_code"], "Sam")


def test_join_room_loses_race_with_start(monkeypatch):
    """If the host starts while someone is joining, the join is refused."""
    room, _ = make_room()
    real_get_room = manager.get_room

    def get_room_then_start(code):
        found = real_get_room(code)
        manager.get_db().sessions.update_one(
            {"_id": found["_id"]}, {"$set": {"status": manager.PLAYING}}
        )
        return found

    monkeypatch.setattr(manager, "get_room", get_room_then_start)
    with pytest.raises(manager.RoomClosed):
        manager.join_room(room["join_code"], "Sam")


def test_signed_in_player_rejoins_same_spot(monkeypatch):
    """A signed-in player who joins twice keeps one spot."""
    monkeypatch.setattr(manager, "mark_seen", lambda *args: None)
    room, _ = make_room()

    _, first_id = manager.join_room(room["join_code"], "Sam", account_id=ACCOUNT_ID)
    updated, second_id = manager.join_room(
        room["join_code"], "Sam", account_id=ACCOUNT_ID
    )

    assert first_id == second_id
    assert len(updated["participants"]) == 2


def test_signed_in_player_can_rejoin_after_start(monkeypatch):
    """A signed-in player who already joined gets back in after the start."""
    monkeypatch.setattr(manager, "mark_seen", lambda *args: None)
    room, host_id = make_room()
    _, player_id = manager.join_room(room["join_code"], "Sam", account_id=ACCOUNT_ID)
    manager.start_room(room["join_code"], host_id)

    _, again = manager.join_room(room["join_code"], "Sam", account_id=ACCOUNT_ID)
    assert again == player_id


def test_signed_in_player_movies_marked_seen(monkeypatch):
    """Joining with an account records the room's movies as seen."""
    seen = []
    monkeypatch.setattr(manager, "mark_seen", lambda a, ids: seen.append((a, ids)))
    room, _ = make_room()

    manager.join_room(room["join_code"], "Sam", account_id=ACCOUNT_ID)

    assert seen == [(ACCOUNT_ID, room["movie_ids"])]


def test_start_room_by_host():
    """The host can start the game."""
    room, host_id = make_room()
    started = manager.start_room(room["join_code"], host_id)
    assert started["status"] == "playing"
    assert "started_at" in started


def test_start_room_by_guest_is_refused():
    """Only the host can start."""
    room, _ = make_room()
    _, player_id = manager.join_room(room["join_code"], "Sam")
    with pytest.raises(manager.NotHost):
        manager.start_room(room["join_code"], player_id)


def test_start_room_twice_is_refused():
    """A game can only be started once."""
    room, host_id = make_room()
    manager.start_room(room["join_code"], host_id)
    with pytest.raises(manager.RoomClosed):
        manager.start_room(room["join_code"], host_id)


def test_public_room_hides_private_fields():
    """The public version leaves out database ids and account ids."""
    room, _ = make_room(account_id=None)
    public = manager.public_room(room)

    assert "_id" not in public
    assert "created_at" not in public
    assert "account_id" not in public["participants"][0]
    assert public["participants"][0]["name"] == "Host"


def test_duplicate_key_error_is_what_db_raises():
    """Sanity check: the join code index rejects duplicates."""
    get_db().sessions.insert_one({"join_code": "SAME11"})
    with pytest.raises(DuplicateKeyError):
        get_db().sessions.insert_one({"join_code": "SAME11"})
