"""HTTP routes for multiplayer rooms.

Lobby
    POST /rooms                    create a room (host)
    GET  /rooms/<code>             room details: name, status, players, progress
    POST /rooms/<code>/join        join a room
    POST /rooms/<code>/start       host starts the game          [player key]

Playing
    GET  /rooms/<code>/matchup     my current two movies         [player key]
    POST /rooms/<code>/vote        pick one of my two movies     [player key]

Final pick
    GET  /rooms/<code>/candidates  everyone's winners, duplicates merged
    POST /rooms/<code>/select      host picks the final movie    [player key]
    GET  /rooms/<code>/result      the final movie, for everyone

Creating or joining a room returns a secret ``player_key``. Routes marked
[player key] need it in an ``X-Player-Key`` header.

Signing in is optional. If the request has a valid ``Authorization: Bearer``
token, the player's account is linked to their spot in the room.
"""

from flask import Blueprint, request

from app.accounts.accounts import current_account
from app.movies.source import TMDBError
from app.sessions import gameplay, manager

bp = Blueprint("rooms", __name__, url_prefix="/rooms")

PLAYER_KEY_HEADER = "X-Player-Key"


@bp.errorhandler(manager.RoomError)
@bp.errorhandler(gameplay.GameplayError)
def room_error(error):
    """Turn room and game problems into a JSON error with the right status."""
    return {"error": str(error)}, error.status


@bp.errorhandler(TMDBError)
def tmdb_unavailable(error):
    """Report TMDB failures as a bad gateway instead of a server crash."""
    return {"error": f"Movie data is unavailable: {error}"}, 502


def _body():
    """Return the JSON body, or an empty dict if there isn't one."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _account_id():
    """Return the signed-in account's id, or None for guests."""
    account = current_account()
    return account["id"] if account else None


def _player_key():
    """Return the ``X-Player-Key`` header, or None."""
    return request.headers.get(PLAYER_KEY_HEADER)


def _joined(room, participant_id, player_key):
    """Response body for creating or joining a room."""
    return {
        "room": manager.public_room(room),
        "participant_id": participant_id,
        "player_key": player_key,
    }


# --- Lobby -------------------------------------------------------------------


@bp.post("")
def create():
    """Create a room. Body: ``{"room_name", "genre_ids", "name"}``."""
    data = _body()
    room, participant_id, player_key = manager.create_room(
        data.get("room_name"),
        data.get("genre_ids"),
        data.get("name"),
        account_id=_account_id(),
    )
    return _joined(room, participant_id, player_key), 201


@bp.get("/<join_code>")
def details(join_code):
    """Room name, status, players and their progress. The pages poll this."""
    return {"room": manager.public_room(manager.get_room(join_code))}


@bp.post("/<join_code>/join")
def join(join_code):
    """Join a room. Body: ``{"name"}``."""
    room, participant_id, player_key = manager.join_room(
        join_code, _body().get("name"), account_id=_account_id()
    )
    return _joined(room, participant_id, player_key), 201


@bp.post("/<join_code>/start")
def start(join_code):
    """Host starts the game."""
    room = manager.start_room(join_code, _player_key())
    return {"room": manager.public_room(room)}


# --- Playing -----------------------------------------------------------------


@bp.get("/<join_code>/matchup")
def matchup(join_code):
    """This player's current two movies and round number."""
    return {"matchup": manager.get_matchup(join_code, _player_key())}


@bp.post("/<join_code>/vote")
def vote(join_code):
    """Pick a movie. Body: ``{"movie_id", "round"}``."""
    data = _body()
    room, next_matchup = manager.vote(
        join_code, _player_key(), data.get("movie_id"), data.get("round")
    )
    return {"room": manager.public_room(room), "matchup": next_matchup}


# --- Final pick --------------------------------------------------------------


@bp.get("/<join_code>/candidates")
def candidates(join_code):
    """Everyone's winning movies, with vote counts and who picked each."""
    return manager.get_candidates(join_code)


@bp.post("/<join_code>/select")
def select(join_code):
    """Host picks the final movie. Body: ``{"movie_id"}``."""
    result = manager.select_final(join_code, _player_key(), _body().get("movie_id"))
    room = manager.get_room(join_code)
    return {"room": manager.public_room(room), "result": result}


@bp.get("/<join_code>/result")
def final_result(join_code):
    """The final movie, once the host has picked it."""
    return {"result": manager.get_final_result(join_code)}
