"""HTTP routes for multiplayer rooms.

POST /rooms                    create a room (host)
GET  /rooms/<code>             room details: name, status, players
POST /rooms/<code>/join        join a room
POST /rooms/<code>/start       host starts the game

Signing in is optional. If the request has a valid ``Authorization: Bearer``
token, the player's account is linked to their spot in the room.
"""

from flask import Blueprint, request

from app.accounts.accounts import current_account
from app.movies.source import TMDBError
from app.sessions import manager

bp = Blueprint("rooms", __name__, url_prefix="/rooms")


@bp.errorhandler(manager.RoomError)
def room_error(error):
    """Turn room problems into a JSON error with the right status code."""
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


@bp.post("")
def create():
    """Create a room. Body: ``{"room_name", "genre_ids", "name"}``."""
    data = _body()
    room, participant_id = manager.create_room(
        data.get("room_name"),
        data.get("genre_ids"),
        data.get("name"),
        account_id=_account_id(),
    )
    return {
        "room": manager.public_room(room),
        "participant_id": participant_id,
    }, 201


@bp.get("/<join_code>")
def details(join_code):
    """Room name, status and players. The lobby polls this."""
    return {"room": manager.public_room(manager.get_room(join_code))}


@bp.post("/<join_code>/join")
def join(join_code):
    """Join a room. Body: ``{"name"}``."""
    room, participant_id = manager.join_room(
        join_code, _body().get("name"), account_id=_account_id()
    )
    return {
        "room": manager.public_room(room),
        "participant_id": participant_id,
    }, 201


@bp.post("/<join_code>/start")
def start(join_code):
    """Host starts the game. Body: ``{"participant_id"}``."""
    room = manager.start_room(join_code, _body().get("participant_id"))
    return {"room": manager.public_room(room)}
