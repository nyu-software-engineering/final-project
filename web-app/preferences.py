"""Read and update only the signed-in player's preferences."""

from bson import ObjectId
from flask import Blueprint, request, session

from data.errors import UserNotFoundError
from data.settings import get_settings, update_settings
from mongo import get_db

api = Blueprint("preferences", __name__)


@api.route("/api/preferences", methods=["GET", "PUT", "PATCH"])
def preferences():
    """Accept partial JSON updates and return the full settings after each save."""
    player = session.get("user_id")
    if not ObjectId.is_valid(player):
        return {"error": "Login required."}, 401
    user_id = ObjectId(player)

    if request.method in {"PUT", "PATCH"}:
        if not request.is_json:
            return {"error": "JSON required."}, 415
        changes = request.get_json(silent=True)
        if not isinstance(changes, dict) or not changes:
            return {"error": "Expected a non-empty settings object."}, 400
        settings = update_settings(get_db(), user_id, changes)
    else:
        settings = get_settings(get_db(), user_id)
        if settings is None:
            raise UserNotFoundError

    return settings, 200, {"Cache-Control": "no-store"}
