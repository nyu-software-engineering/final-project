"""Multiplayer pages.

Flow:
    /multi/start          host names the room, enters their name, picks genres
    /multi/<code>         lobby: share link, who's joined, host's Start button
    /multi/<code>/join    friends open the shared link and enter their name
    /multi/<code>/start   host presses Start (form post, no page of its own)

Each browser remembers which player it is in the Flask session cookie,
under ``players[<join code>]``.
"""

from flask import (
    Blueprint,
    abort,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from . import api_client

bp = Blueprint("multi", __name__, url_prefix="/multi")

TRY_AGAIN = "Something went wrong on our end. Please try again."


def _load_genres():
    """Fetch genres from the backend; return ``(genres, error_message)``."""
    try:
        return api_client.get_genres(), None
    except api_client.BackendError:
        return [], "Couldn't load genres right now. Try refreshing the page."


def _remember_player(join_code, participant_id):
    """Save which player this browser is in a room."""
    players = session.get("players", {})
    players[join_code] = participant_id
    session["players"] = players


def _current_player(join_code):
    """Return this browser's player id in a room, or None."""
    return session.get("players", {}).get(join_code)


def _get_room_or_404(join_code):
    """Load a room, or show the not-found page."""
    try:
        return api_client.get_room(join_code)
    except api_client.RoomNotFound:
        abort(404, description="No room has that code. Check the link and try again.")


@bp.route("/start", methods=["GET", "POST"])
def start():
    """Host names the party room, enters their name and picks genres."""
    genres, error = _load_genres()
    room_name = ""
    host_name = ""
    picked = []

    if request.method == "POST":
        room_name = request.form.get("room_name", "").strip()
        host_name = request.form.get("host_name", "").strip()
        picked = request.form.getlist("genres", type=int)

        if not room_name:
            error = "Give your party room a name."
        elif not host_name:
            error = "Enter your name so your friends know who's hosting."
        elif not picked:
            error = "Pick at least one genre."
        else:
            try:
                room, host_id = api_client.create_room(room_name, picked, host_name)
            except api_client.RoomError as room_error:
                error = room_error.message or TRY_AGAIN
            except api_client.BackendError:
                error = TRY_AGAIN
            else:
                _remember_player(room["join_code"], host_id)
                return redirect(url_for("multi.lobby", join_code=room["join_code"]))

    return render_template(
        "start_multi.html",
        genres=genres,
        error=error,
        room_name=room_name,
        host_name=host_name,
        picked=picked,
    )


@bp.get("/<join_code>")
def lobby(join_code):
    """Waiting room: share link, players, and the host's Start button."""
    room = _get_room_or_404(join_code)
    participant_id = _current_player(room["join_code"])
    if participant_id is None:
        return redirect(url_for("multi.join", join_code=room["join_code"]))

    return render_template(
        "lobby_multi.html",
        room=room,
        is_host=participant_id == room["host_id"],
        share_link=url_for("multi.join", join_code=room["join_code"], _external=True),
    )


@bp.route("/<join_code>/join", methods=["GET", "POST"])
def join(join_code):
    """Friends from the group chat enter their name to join."""
    room = _get_room_or_404(join_code)
    if _current_player(room["join_code"]) is not None:
        return redirect(url_for("multi.lobby", join_code=room["join_code"]))

    error = None
    name = ""
    if room["status"] != "lobby":
        error = "This game already started, so you can't join it."
    elif request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            error = "Enter your name so your friends know who you are."
        else:
            try:
                room, participant_id = api_client.join_room(room["join_code"], name)
            except api_client.RoomClosed:
                error = "This game already started, so you can't join it."
            except api_client.RoomError as room_error:
                error = room_error.message or TRY_AGAIN
            except api_client.BackendError:
                error = TRY_AGAIN
            else:
                _remember_player(room["join_code"], participant_id)
                return redirect(url_for("multi.lobby", join_code=room["join_code"]))

    return render_template("join_multi.html", room=room, error=error, name=name)


@bp.post("/<join_code>/start")
def start_game(join_code):
    """Host starts the game for everyone."""
    room = _get_room_or_404(join_code)
    participant_id = _current_player(room["join_code"])
    if participant_id != room["host_id"]:
        abort(403)
    try:
        api_client.start_room(room["join_code"], participant_id)
    except api_client.RoomClosed:
        pass  # Already started (e.g. a double-click); the lobby shows that.
    return redirect(url_for("multi.lobby", join_code=room["join_code"]))
