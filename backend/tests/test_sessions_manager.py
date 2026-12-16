"""Tests for multiplayer room logic."""

from unittest.mock import Mock

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.db import get_db
from app.matchup import results
from app.matchup.algorithm import TOTAL_ROUNDS
from app.sessions import gameplay, manager

ACCOUNT_ID = str(ObjectId())


def fake_pool(genre_ids, count, exclude_ids=()):
    """Return ``count`` fake movies, skipping excluded ids."""
    del genre_ids
    ids = [tmdb_id for tmdb_id in range(1, 100) if tmdb_id not in exclude_ids]
    return [{"tmdb_id": tmdb_id} for tmdb_id in ids[:count]]


def fake_movie(tmdb_id):
    """Movie details for an id."""
    return {"tmdb_id": tmdb_id, "title": f"Movie {tmdb_id}"}


@pytest.fixture(autouse=True)
def fixture_context(app, monkeypatch):
    """Run every test inside the app with fake movies."""
    monkeypatch.setattr(manager, "get_movie_pool", fake_pool)
    monkeypatch.setattr(
        gameplay, "get_movies", lambda ids: [fake_movie(i) for i in ids]
    )
    monkeypatch.setattr(results, "get_movie", fake_movie)
    with app.app_context():
        yield


def make_room(account_id=None):
    """Create a room. Returns ``(room, host_id, host_key)``."""
    return manager.create_room("Movie night", [35], "Host", account_id=account_id)


@pytest.fixture(name="game")
def fixture_game():
    """A started room with the host and Sam. Returns their codes and keys."""
    room, _, host_key = make_room()
    code = room["join_code"]
    _, sam_id, sam_key = manager.join_room(code, "Sam")
    manager.start_room(code, host_key)
    return {"code": code, "host_key": host_key, "sam_id": sam_id, "sam_key": sam_key}


def play_all_rounds(code, player_key, pick="winner"):
    """Play every round, always keeping the current winner (or the challenger)."""
    room = None
    for _ in range(TOTAL_ROUNDS):
        view = manager.get_matchup(code, player_key)
        movie = view["movies"][0 if pick == "winner" else 1]
        room, _ = manager.vote(code, player_key, movie["tmdb_id"], view["round"])
    return room


# --- Creating rooms ----------------------------------------------------------


def test_pool_size_matches_jades_rounds():
    """A room gets one more movie than the number of rounds."""
    assert manager.POOL_SIZE == TOTAL_ROUNDS + 1


def test_create_room_saves_room_and_host():
    """A new room is in the lobby with the host as its only player."""
    room, host_id, host_key = make_room()

    saved = get_db().sessions.find_one({"join_code": room["join_code"]})
    assert saved["mode"] == "multi"
    assert saved["status"] == "lobby"
    assert saved["room_name"] == "Movie night"
    assert saved["genre_ids"] == [35]
    assert len(saved["movie_ids"]) == manager.POOL_SIZE
    assert saved["host_id"] == host_id
    assert saved["final_movie_id"] is None
    host = saved["participants"][0]
    assert host["name"] == "Host"
    assert host["is_host"] is True
    assert host["game_state"] is None
    assert host_key and host_key not in str(saved)


def test_join_code_looks_right():
    """Join codes are 6 characters from the easy-to-read alphabet."""
    room, _, _ = make_room()
    code = room["join_code"]
    assert len(code) == manager.JOIN_CODE_LENGTH
    assert all(letter in manager.JOIN_CODE_ALPHABET for letter in code)


def test_create_room_trims_names():
    """Extra spaces around names are removed."""
    room, _, _ = manager.create_room("  Movie night ", ["35"], " Host ")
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


def test_create_room_needs_a_full_pool(monkeypatch):
    """A room needs all 21 movies so every player can play 20 rounds."""
    monkeypatch.setattr(
        manager, "get_movie_pool", lambda *a, **k: fake_pool([], manager.POOL_SIZE - 1)
    )
    with pytest.raises(manager.RoomError, match="only have 20 movies"):
        make_room()


def test_create_room_retries_taken_join_code(monkeypatch):
    """If a join code is already used, a new one is picked."""
    codes = iter(["AAAAAA", "AAAAAA", "BBBBBB"])
    monkeypatch.setattr(manager, "_new_join_code", lambda: next(codes))

    first, _, _ = make_room()
    second, _, _ = make_room()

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

    room, _, _ = make_room(account_id=ACCOUNT_ID)

    assert 1 not in room["movie_ids"] and 2 not in room["movie_ids"]
    assert seen == [(ACCOUNT_ID, room["movie_ids"])]
    assert room["participants"][0]["account_id"] == ACCOUNT_ID


def test_get_room_is_case_insensitive():
    """Codes typed in lowercase still find the room."""
    room, _, _ = make_room()
    assert manager.get_room(room["join_code"].lower())["_id"] == room["_id"]


def test_get_room_unknown_code():
    """Unknown codes raise RoomNotFound."""
    with pytest.raises(manager.RoomNotFound):
        manager.get_room("NOPE99")


# --- Joining -----------------------------------------------------------------


def test_join_room_adds_player():
    """Joining adds a new non-host player with their own key."""
    room, _, host_key = make_room()
    updated, player_id, player_key = manager.join_room(room["join_code"], "Sam")

    names = [p["name"] for p in updated["participants"]]
    assert names == ["Host", "Sam"]
    sam = updated["participants"][1]
    assert sam["id"] == player_id
    assert sam["is_host"] is False
    assert sam["finished"] is False
    assert player_key != host_key


def test_join_room_requires_name():
    """Players need a name to join."""
    room, _, _ = make_room()
    with pytest.raises(manager.RoomError, match="Your name is required"):
        manager.join_room(room["join_code"], "  ")


def test_join_room_after_start_is_closed(game):
    """No one can join once the game has started."""
    with pytest.raises(manager.RoomClosed):
        manager.join_room(game["code"], "Late")


def test_join_room_loses_race_with_start(monkeypatch):
    """If the host starts while someone is joining, the join is refused."""
    room, _, _ = make_room()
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


def test_signed_in_player_rejoins_same_spot_with_new_key(monkeypatch):
    """A signed-in player who joins twice keeps one spot; the old key stops working."""
    monkeypatch.setattr(manager, "mark_seen", lambda *args: None)
    room, _, host_key = make_room()
    code = room["join_code"]

    _, first_id, first_key = manager.join_room(code, "Sam", account_id=ACCOUNT_ID)
    updated, second_id, second_key = manager.join_room(
        code, "Sam", account_id=ACCOUNT_ID
    )

    assert first_id == second_id
    assert len(updated["participants"]) == 2
    assert first_key != second_key
    manager.start_room(code, host_key)
    assert manager.get_matchup(code, second_key)["round"] == 1
    with pytest.raises(manager.NotAPlayer):
        manager.get_matchup(code, first_key)


def test_signed_in_player_can_rejoin_after_start(monkeypatch):
    """A signed-in player who already joined gets back in after the start."""
    monkeypatch.setattr(manager, "mark_seen", lambda *args: None)
    room, _, host_key = make_room()
    code = room["join_code"]
    _, player_id, _ = manager.join_room(code, "Sam", account_id=ACCOUNT_ID)
    manager.start_room(code, host_key)

    _, again, _ = manager.join_room(code, "Sam", account_id=ACCOUNT_ID)
    assert again == player_id


def test_signed_in_player_movies_marked_seen(monkeypatch):
    """Joining with an account records the room's movies as seen."""
    seen = []
    monkeypatch.setattr(manager, "mark_seen", lambda a, ids: seen.append((a, ids)))
    room, _, _ = make_room()

    manager.join_room(room["join_code"], "Sam", account_id=ACCOUNT_ID)

    assert seen == [(ACCOUNT_ID, room["movie_ids"])]


# --- Starting ----------------------------------------------------------------


def test_start_gives_everyone_the_same_game():
    """Starting gives each player their own game of the room's movies."""
    room, _, host_key = make_room()
    code = room["join_code"]
    manager.join_room(code, "Sam")

    started = manager.start_room(code, host_key)

    assert started["status"] == "playing"
    assert "started_at" in started
    states = [p["game_state"] for p in started["participants"]]
    assert len(states) == 2
    assert states[0] == states[1]
    assert states[0]["winner_id"] == room["movie_ids"][0]
    assert states[0]["rounds_completed"] == 0


def test_start_by_guest_is_refused():
    """Only the host's key can start the game."""
    room, _, _ = make_room()
    _, _, sam_key = manager.join_room(room["join_code"], "Sam")
    with pytest.raises(manager.NotHost):
        manager.start_room(room["join_code"], sam_key)


@pytest.mark.parametrize("bad_key", [None, "", "not-a-real-key"])
def test_start_without_a_valid_key(bad_key):
    """Knowing the host's public id isn't enough; you need their key."""
    room, host_id, _ = make_room()
    for key in (bad_key, host_id):
        with pytest.raises(manager.NotAPlayer):
            manager.start_room(room["join_code"], key)


def test_start_twice_is_refused(game):
    """A game can only be started once."""
    with pytest.raises(manager.RoomClosed):
        manager.start_room(game["code"], game["host_key"])


def test_start_includes_someone_who_joins_at_the_same_time(monkeypatch):
    """If someone joins while the host starts, they still get a game."""
    room, _, host_key = make_room()
    code = room["join_code"]
    real_get_room = manager.get_room
    calls = {"count": 0}

    def get_room_with_late_join(join_code):
        found = real_get_room(join_code)
        calls["count"] += 1
        if calls["count"] == 1:
            late, _ = manager._new_participant(  # pylint: disable=protected-access
                "Late", None, is_host=False
            )
            get_db().sessions.update_one(
                {"_id": found["_id"]}, {"$push": {"participants": late}}
            )
        return found

    monkeypatch.setattr(manager, "get_room", get_room_with_late_join)
    started = manager.start_room(code, host_key)

    assert [p["name"] for p in started["participants"]] == ["Host", "Late"]
    assert all(p["game_state"] for p in started["participants"])


# --- Playing -----------------------------------------------------------------


def test_matchup_before_start():
    """There are no movies to pick from until the host starts."""
    room, _, host_key = make_room()
    with pytest.raises(manager.RoomClosed, match="hasn't started"):
        manager.get_matchup(room["join_code"], host_key)


def test_matchup_shows_round_one(game):
    """Each player starts on round 1 with the first two movies."""
    view = manager.get_matchup(game["code"], game["sam_key"])
    assert view["round"] == 1
    assert view["total_rounds"] == TOTAL_ROUNDS
    assert [m["title"] for m in view["movies"]] == ["Movie 1", "Movie 2"]


def test_matchup_needs_a_key(game):
    """You can only see your own matchup."""
    with pytest.raises(manager.NotAPlayer):
        manager.get_matchup(game["code"], None)


def test_vote_moves_only_that_player_forward(game):
    """A vote advances the voter; everyone else stays where they are."""
    code = game["code"]
    room, next_view = manager.vote(code, game["sam_key"], 2, 1)

    assert next_view["round"] == 2
    assert [m["tmdb_id"] for m in next_view["movies"]] == [2, 3]
    progress = {
        p["name"]: p["game_state"]["rounds_completed"] for p in room["participants"]
    }
    assert progress == {"Host": 0, "Sam": 1}
    assert manager.get_matchup(code, game["host_key"])["round"] == 1


def test_vote_before_start():
    """Votes aren't accepted in the lobby."""
    room, _, host_key = make_room()
    with pytest.raises(manager.RoomClosed):
        manager.vote(room["join_code"], host_key, 1, 1)


def test_vote_for_movie_not_shown(game):
    """Only the two movies on screen can be picked."""
    with pytest.raises(gameplay.InvalidChoice):
        manager.vote(game["code"], game["sam_key"], 15, 1)


def test_double_click_counts_once(game):
    """Sending the same round twice only records one pick."""
    manager.vote(game["code"], game["sam_key"], 1, 1)
    with pytest.raises(gameplay.StaleRound):
        manager.vote(game["code"], game["sam_key"], 1, 1)


def test_two_saves_of_the_same_round_count_once(game, monkeypatch):
    """If two picks for one round arrive at once, only one is saved."""
    code = game["code"]
    real_get_room = manager.get_room
    stale_room = real_get_room(code)
    manager.vote(code, game["sam_key"], 1, 1)

    monkeypatch.setattr(manager, "get_room", lambda join_code: stale_room)
    with pytest.raises(gameplay.StaleRound):
        manager.vote(code, game["sam_key"], 2, 1)
    monkeypatch.setattr(manager, "get_room", real_get_room)

    sam = real_get_room(code)["participants"][1]
    assert sam["game_state"]["rounds_completed"] == 1


def test_finishing_marks_player_done(game):
    """After 20 rounds a player is finished, but the room waits for others."""
    room = play_all_rounds(game["code"], game["sam_key"])
    sam = room["participants"][1]
    assert sam["finished"] is True
    assert sam["game_state"]["completed"] is True
    assert room["status"] == "playing"

    view = manager.get_matchup(game["code"], game["sam_key"])
    assert view["completed"] is True
    assert not view["movies"]


def test_vote_after_finishing(game):
    """No more votes after your last round."""
    play_all_rounds(game["code"], game["sam_key"])
    with pytest.raises(gameplay.GameOver):
        manager.vote(game["code"], game["sam_key"], 1, TOTAL_ROUNDS + 1)


def test_everyone_finishing_moves_to_selecting(game):
    """When the last player finishes, the room moves to the host's pick."""
    play_all_rounds(game["code"], game["sam_key"])
    room = play_all_rounds(game["code"], game["host_key"], pick="challenger")
    assert room["status"] == "selecting"


# --- Final pick --------------------------------------------------------------


@pytest.fixture(name="finished_game")
def fixture_finished_game(game):
    """Sam keeps movie 1 every round; the host keeps picking the challenger."""
    play_all_rounds(game["code"], game["sam_key"])
    play_all_rounds(game["code"], game["host_key"], pick="challenger")
    return game


def test_candidates_before_everyone_finishes(game):
    """The shortlist isn't ready until everyone's done."""
    with pytest.raises(manager.RoomClosed, match="Not everyone"):
        manager.get_candidates(game["code"])


def test_candidates_use_jades_shortlist(finished_game):
    """The shortlist has each player's winner and who picked it."""
    shortlist = manager.get_candidates(finished_game["code"])
    picked_by = {
        c["movie"]["tmdb_id"]: c["selected_by"] for c in shortlist["candidates"]
    }
    assert picked_by == {21: ["Host"], 1: ["Sam"]}
    assert shortlist["total_participants"] == 2


def test_host_selects_final_movie(finished_game):
    """The host picks from the shortlist and the room is done."""
    code = finished_game["code"]
    result = manager.select_final(code, finished_game["host_key"], 1)

    assert result["winner"]["tmdb_id"] == 1
    assert result["selected_by"] == ["Sam"]
    room = manager.get_room(code)
    assert room["status"] == "done"
    assert room["final_movie_id"] == 1
    assert manager.get_final_result(code)["winner"]["tmdb_id"] == 1
    assert manager.get_candidates(code)["total_participants"] == 2


def test_select_accepts_id_sent_as_text(finished_game):
    """Form values arrive as text."""
    result = manager.select_final(
        finished_game["code"], finished_game["host_key"], "21"
    )
    assert result["winner"]["tmdb_id"] == 21


def test_guest_cannot_select(finished_game):
    """Only the host's key can pick the final movie."""
    with pytest.raises(manager.NotHost):
        manager.select_final(finished_game["code"], finished_game["sam_key"], 1)


@pytest.mark.parametrize("movie_id", [5, "abc", None])
def test_select_movie_not_on_shortlist(finished_game, movie_id):
    """The host can only pick a movie someone actually won with."""
    with pytest.raises(manager.RoomError, match="shortlist"):
        manager.select_final(finished_game["code"], finished_game["host_key"], movie_id)


def test_select_before_everyone_finishes(game):
    """The host can't pick until everyone's done."""
    with pytest.raises(manager.RoomClosed, match="Not everyone"):
        manager.select_final(game["code"], game["host_key"], 1)


def test_select_twice(finished_game):
    """Once picked, the final movie can't be changed."""
    manager.select_final(finished_game["code"], finished_game["host_key"], 1)
    with pytest.raises(manager.RoomClosed, match="already picked"):
        manager.select_final(finished_game["code"], finished_game["host_key"], 21)


def test_select_loses_race_with_another_select(finished_game, monkeypatch):
    """If two picks arrive at once, only the first one counts."""
    code = finished_game["code"]
    real_get_room = manager.get_room
    stale_room = real_get_room(code)
    manager.select_final(code, finished_game["host_key"], 1)

    monkeypatch.setattr(manager, "get_room", lambda join_code: stale_room)
    with pytest.raises(manager.RoomClosed, match="already picked"):
        manager.select_final(code, finished_game["host_key"], 21)
    monkeypatch.setattr(manager, "get_room", real_get_room)
    assert real_get_room(code)["final_movie_id"] == 1


def test_final_result_before_pick(finished_game):
    """There's no final movie until the host picks."""
    with pytest.raises(manager.RoomClosed, match="hasn't picked"):
        manager.get_final_result(finished_game["code"])


# --- Public room -------------------------------------------------------------


def test_public_room_hides_private_fields(game):
    """The public version leaves out keys, accounts and players' games."""
    manager.vote(game["code"], game["sam_key"], 1, 1)
    public = manager.public_room(manager.get_room(game["code"]))

    assert "_id" not in public
    assert "created_at" not in public
    assert public["total_rounds"] == TOTAL_ROUNDS
    assert public["final_movie_id"] is None
    for player in public["participants"]:
        assert set(player) == {"id", "name", "is_host", "finished", "rounds_completed"}
    progress = {p["name"]: p["rounds_completed"] for p in public["participants"]}
    assert progress == {"Host": 0, "Sam": 1}


def test_public_room_before_start_shows_zero_rounds():
    """Before the game starts everyone is on 0 rounds."""
    room, _, _ = make_room()
    assert manager.public_room(room)["participants"][0]["rounds_completed"] == 0


def test_duplicate_key_error_is_what_db_raises():
    """Sanity check: the join code index rejects duplicates."""
    get_db().sessions.insert_one({"join_code": "SAME11"})
    with pytest.raises(DuplicateKeyError):
        get_db().sessions.insert_one({"join_code": "SAME11"})
