"""Multiplayer rooms: create, join, play 20 rounds each, then the host picks.

Rooms are stored in the ``sessions`` collection with ``mode: "multi"``::

    {
        "join_code": "K7Q2MX",
        "mode": "multi",
        "room_name": "Friday movie night",
        "genre_ids": [35, 27],
        "movie_ids": [<21 tmdb ids>],   # everyone in the room plays these
        "status": "lobby" | "playing" | "selecting" | "done",
        "host_id": "<participant id>",
        "participants": [
            {"id": "...", "name": "Sanjana", "account_id": "..." | None,
             "key_hash": "...", "is_host": True, "finished": False,
             "game_state": {...} | None, "joined_at": datetime},
        ],
        "final_movie_id": None | <tmdb id>,
        "created_at": datetime,
    }

Status flow: lobby -> playing (host starts) -> selecting (everyone finished)
-> done (host picked the final movie).

Players don't need an account: each one gets a ``participant id`` (public,
shown to everyone) and a secret ``player key`` (only sent to that player).
Anything a player does as themselves (start, vote, pick) needs their key,
so no one can act as the host or vote for someone else.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime

from pymongo.errors import DuplicateKeyError

from app.db import get_db
from app.matchup.algorithm import TOTAL_ROUNDS
from app.matchup.results import get_multiplayer_results, select_multiplayer_winner
from app.movies import get_movie_pool
from app.profile import get_excluded_ids, mark_seen
from app.sessions import gameplay

MODE = "multi"
LOBBY = "lobby"
PLAYING = "playing"
SELECTING = "selecting"
DONE = "done"

# Jade's winner-stays algorithm needs one more movie than it has rounds
POOL_SIZE = TOTAL_ROUNDS + 1

# Join codes skip letters and numbers that look alike (0/O, 1/I/L)
JOIN_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
JOIN_CODE_LENGTH = 6

MAX_ROOM_NAME = 40
MAX_PLAYER_NAME = 32


class RoomError(Exception):
    """A room request that can't be done; ``status`` is the HTTP status code."""

    status = 400


class RoomNotFound(RoomError):
    """No room has that join code."""

    status = 404


class NotHost(RoomError):
    """Only the host can do this."""

    status = 403


class NotAPlayer(RoomError):
    """The player key is missing or doesn't belong to anyone in the room."""

    status = 403


class RoomClosed(RoomError):
    """The room isn't at the right stage for this (e.g. joining after start)."""

    status = 409


def _clean_text(value, label, max_length):
    """Trim a name and check its length."""
    if not isinstance(value, str) or not value.strip():
        raise RoomError(f"{label} is required")
    value = value.strip()
    if len(value) > max_length:
        raise RoomError(f"{label} must be {max_length} characters or fewer")
    return value


def _clean_genre_ids(genre_ids):
    """Check that at least one genre id was given, and that they are numbers."""
    if not isinstance(genre_ids, list) or not genre_ids:
        raise RoomError("Pick at least one genre")
    try:
        return [int(genre_id) for genre_id in genre_ids]
    except (TypeError, ValueError) as error:
        raise RoomError("Genre ids must be numbers") from error


def _new_join_code():
    """Make a random join code like ``K7Q2MX``."""
    return "".join(secrets.choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH))


def _hash_key(player_key):
    """Store keys hashed, so the database never holds the real key."""
    return hashlib.sha256(player_key.encode()).hexdigest()


def _new_participant(name, account_id, is_host):
    """Build a player entry. Returns ``(participant, player_key)``."""
    player_key = secrets.token_urlsafe(24)
    participant = {
        "id": secrets.token_hex(6),
        "name": name,
        "account_id": account_id,
        "key_hash": _hash_key(player_key),
        "is_host": is_host,
        "finished": False,
        "game_state": None,
        "joined_at": datetime.now(UTC),
    }
    return participant, player_key


def _player_for_key(room, player_key):
    """Return the participant this key belongs to, or raise ``NotAPlayer``."""
    if isinstance(player_key, str) and player_key:
        key_hash = _hash_key(player_key)
        for player in room["participants"]:
            if hmac.compare_digest(player.get("key_hash", ""), key_hash):
                return player
    raise NotAPlayer("Player key missing or not recognized")


def _host_for_key(room, player_key):
    """Return the host if this key is theirs, or raise."""
    player = _player_for_key(room, player_key)
    if player["id"] != room["host_id"]:
        raise NotHost("Only the host can do this")
    return player


def _rounds_completed(player):
    """How many rounds a player has played (0 before the game starts)."""
    state = player.get("game_state")
    return state["rounds_completed"] if state else 0


def public_room(room):
    """Return a room without database-only or private fields.

    Keys, account ids and each player's game (which would reveal their
    winner early) are left out.
    """
    return {
        "join_code": room["join_code"],
        "mode": room["mode"],
        "room_name": room["room_name"],
        "genre_ids": room["genre_ids"],
        "movie_ids": room["movie_ids"],
        "status": room["status"],
        "host_id": room["host_id"],
        "total_rounds": TOTAL_ROUNDS,
        "final_movie_id": room.get("final_movie_id"),
        "participants": [
            {
                "id": player["id"],
                "name": player["name"],
                "is_host": player["is_host"],
                "finished": player["finished"],
                "rounds_completed": _rounds_completed(player),
            }
            for player in room["participants"]
        ],
    }


# --- Lobby -------------------------------------------------------------------


def create_room(room_name, genre_ids, host_name, account_id=None):
    """Create a room and add the host as its first player.

    Returns ``(room, host_participant_id, host_player_key)``.
    """
    room_name = _clean_text(room_name, "Room name", MAX_ROOM_NAME)
    host_name = _clean_text(host_name, "Your name", MAX_PLAYER_NAME)
    genre_ids = _clean_genre_ids(genre_ids)

    movies = get_movie_pool(
        genre_ids, count=POOL_SIZE, exclude_ids=get_excluded_ids(account_id)
    )
    if len(movies) < POOL_SIZE:
        raise RoomError(
            f"Those genres only have {len(movies)} movies, and a game needs "
            f"{POOL_SIZE}. Try fewer or different genres."
        )
    movie_ids = [movie["tmdb_id"] for movie in movies]

    host, host_key = _new_participant(host_name, account_id, is_host=True)
    room = {
        "mode": MODE,
        "room_name": room_name,
        "genre_ids": genre_ids,
        "movie_ids": movie_ids,
        "status": LOBBY,
        "host_id": host["id"],
        "participants": [host],
        "final_movie_id": None,
        "created_at": datetime.now(UTC),
    }

    # A join code could already be taken; the database rejects duplicates,
    # so just try another one.
    while True:
        room["join_code"] = _new_join_code()
        room.pop("_id", None)
        try:
            get_db().sessions.insert_one(room)
            break
        except DuplicateKeyError:
            continue

    if account_id is not None:
        mark_seen(account_id, movie_ids)
    return room, host["id"], host_key


def get_room(join_code):
    """Return the room with this join code, or raise ``RoomNotFound``."""
    room = get_db().sessions.find_one(
        {"join_code": str(join_code).upper(), "mode": MODE}
    )
    if room is None:
        raise RoomNotFound("No room has that code")
    return room


def join_room(join_code, name, account_id=None):
    """Add a player to a room that hasn't started yet.

    Returns ``(room, participant_id, player_key)``. A signed-in player who
    already joined gets their existing spot back (with a fresh key).
    """
    name = _clean_text(name, "Your name", MAX_PLAYER_NAME)
    room = get_room(join_code)

    if account_id is not None:
        for player in room["participants"]:
            if player["account_id"] == account_id:
                player_key = secrets.token_urlsafe(24)
                get_db().sessions.update_one(
                    {"_id": room["_id"], "participants.id": player["id"]},
                    {"$set": {"participants.$.key_hash": _hash_key(player_key)}},
                )
                return get_room(join_code), player["id"], player_key

    if room["status"] != LOBBY:
        raise RoomClosed("This game already started")

    player, player_key = _new_participant(name, account_id, is_host=False)
    result = get_db().sessions.update_one(
        {"_id": room["_id"], "status": LOBBY},
        {"$push": {"participants": player}},
    )
    if result.modified_count == 0:
        # The host started the game between our read and our update
        raise RoomClosed("This game already started")

    if account_id is not None:
        mark_seen(account_id, room["movie_ids"])
    return get_room(join_code), player["id"], player_key


def start_room(join_code, player_key):
    """Host starts the game: every player gets their own game of the same movies."""
    room = get_room(join_code)
    _host_for_key(room, player_key)
    if room["status"] != LOBBY:
        raise RoomClosed("This game already started")

    participants = [
        dict(player, game_state=gameplay.new_game(room["movie_ids"]))
        for player in room["participants"]
    ]
    # Only start if no one joined since we read the room; otherwise the new
    # player would be left without a game.
    result = get_db().sessions.update_one(
        {
            "_id": room["_id"],
            "status": LOBBY,
            "participants": {"$size": len(participants)},
        },
        {
            "$set": {
                "status": PLAYING,
                "participants": participants,
                "started_at": datetime.now(UTC),
            }
        },
    )
    if result.modified_count == 0:
        return start_room(join_code, player_key)
    return get_room(join_code)


# --- Playing -----------------------------------------------------------------


def get_matchup(join_code, player_key):
    """Return this player's current two movies (see ``gameplay.matchup_view``)."""
    room = get_room(join_code)
    player = _player_for_key(room, player_key)
    if room["status"] == LOBBY:
        raise RoomClosed("The game hasn't started yet")
    return gameplay.matchup_view(player["game_state"])


def vote(join_code, player_key, movie_id, round_number):
    """Record one pick for this player. Returns ``(room, next_matchup)``.

    When this player's last pick makes everyone finished, the room moves on
    to ``selecting``.
    """
    room = get_room(join_code)
    player = _player_for_key(room, player_key)
    if room["status"] == LOBBY:
        raise RoomClosed("The game hasn't started yet")

    old_state = player["game_state"]
    new_state = gameplay.play(old_state, movie_id, round_number)

    # Only save if this round hasn't been saved already (two quick clicks)
    result = get_db().sessions.update_one(
        {
            "_id": room["_id"],
            "participants": {
                "$elemMatch": {
                    "id": player["id"],
                    "game_state.rounds_completed": old_state["rounds_completed"],
                }
            },
        },
        {
            "$set": {
                "participants.$.game_state": new_state,
                "participants.$.finished": new_state["completed"],
            }
        },
    )
    if result.modified_count == 0:
        raise gameplay.StaleRound("That round was already played")

    room = get_room(join_code)
    if room["status"] == PLAYING and all(p["finished"] for p in room["participants"]):
        get_db().sessions.update_one(
            {"_id": room["_id"], "status": PLAYING}, {"$set": {"status": SELECTING}}
        )
        room = get_room(join_code)
    return room, gameplay.matchup_view(new_state)


# --- Host picks the final movie ----------------------------------------------


def get_candidates(join_code):
    """Everyone's winning movies, duplicates merged (Jade's shortlist)."""
    room = get_room(join_code)
    if room["status"] not in (SELECTING, DONE):
        raise RoomClosed("Not everyone has finished yet")
    return get_multiplayer_results(room["participants"])


def select_final(join_code, player_key, movie_id):
    """Host picks the final movie from the shortlist. Returns the result."""
    room = get_room(join_code)
    _host_for_key(room, player_key)
    if room["status"] != SELECTING:
        raise RoomClosed(
            "The movie was already picked"
            if room["status"] == DONE
            else "Not everyone has finished yet"
        )

    try:
        movie_id = int(movie_id)
        result = select_multiplayer_winner(room["participants"], movie_id)
    except (TypeError, ValueError) as error:
        raise RoomError("Pick one of the movies on the shortlist") from error

    updated = get_db().sessions.update_one(
        {"_id": room["_id"], "status": SELECTING},
        {
            "$set": {
                "status": DONE,
                "final_movie_id": movie_id,
                "finished_at": datetime.now(UTC),
            }
        },
    )
    if updated.modified_count == 0:
        raise RoomClosed("The movie was already picked")
    return result


def get_final_result(join_code):
    """The movie the host picked, for everyone in the room."""
    room = get_room(join_code)
    if room["status"] != DONE:
        raise RoomClosed("The host hasn't picked the movie yet")
    return select_multiplayer_winner(room["participants"], room["final_movie_id"])
