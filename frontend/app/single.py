"""Singleplayer pages"""

from flask import Blueprint, render_template, request

from . import api_client

# group related routes so they can be registered on app together
# every single player page will have /single in URL
bp = Blueprint("single", __name__, url_prefix="/single")


# get list of genres
def _load_genres():
    """get genres from backend; return ``(genres, error_message)``."""
    try:
        return api_client.get_genres(), None
    except api_client.BackendError:
        return [], "Unable to load genres, please refresh the page."


@bp.route("/start", methods=["GET", "POST"])
def start():
    """player picks genres to start a singleplayer session"""
    genres, error = _load_genres()
    picked = []

    if request.method == "POST":
        picked = request.form.getlist("genres", type=int)

        if not picked:
            error = "Choose at least one genre."
        else:
            # TODO: once the backend sessions route exists, create the session
            # here and redirect to the this-or-that page instead.
            picked_names = [g["name"] for g in genres if g["id"] in picked]
            return render_template(
                "start_single.html",
                created=True,
                picked_names=picked_names,
            )

    return render_template(
        "start_single.html",
        genres=genres,
        error=error,
        picked=picked,
    )
