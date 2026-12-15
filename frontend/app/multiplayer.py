"""Multiplayer pages."""

from flask import Blueprint, render_template, request

from . import api_client

bp = Blueprint("multi", __name__, url_prefix="/multi")


def _load_genres():
    """Fetch genres from the backend; return ``(genres, error_message)``."""
    try:
        return api_client.get_genres(), None
    except api_client.BackendError:
        return [], "Couldn't load genres right now. Try refreshing the page."


@bp.route("/start", methods=["GET", "POST"])
def start():
    """Host names the party room and picks genres."""
    genres, error = _load_genres()
    room_name = ""
    picked = []

    if request.method == "POST":
        room_name = request.form.get("room_name", "").strip()
        picked = request.form.getlist("genres", type=int)

        if not room_name:
            error = "Give your party room a name."
        elif not picked:
            error = "Pick at least one genre."
        else:
            # TODO: once the backend sessions route exists, create the room
            # here and redirect to the lobby page instead.
            picked_names = [g["name"] for g in genres if g["id"] in picked]
            return render_template(
                "start_multi.html",
                created=True,
                room_name=room_name,
                picked_names=picked_names,
            )

    return render_template(
        "start_multi.html",
        genres=genres,
        error=error,
        room_name=room_name,
        picked=picked,
    )
