"""HTTP routes for the signed-in user's profile."""

from functools import wraps

from flask import Blueprint, g

from app.accounts.accounts import current_account
from app.movies import get_movie, get_movies
from app.movies.source import TMDBError
from app.profile import history

bp = Blueprint("profile", __name__, url_prefix="/profile")


def login_required(view):
    """Reject requests without a valid bearer token; set ``g.account``."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        account = current_account()
        if account is None:
            return {"error": "Sign in required"}, 401
        g.account = account
        return view(*args, **kwargs)

    return wrapper


@bp.errorhandler(TMDBError)
def tmdb_unavailable(error):
    """Report TMDB failures as a bad gateway instead of a server crash."""
    return {"error": f"Movie data is unavailable: {error}"}, 502


@bp.get("")
@login_required
def profile():
    """Return the account and its watched movies, newest first."""
    watched = get_movies(history.watched_ids(g.account["id"]))
    return {"account": g.account, "watched": watched, "watched_count": len(watched)}


@bp.post("/watched/<int:tmdb_id>")
@login_required
def add_watched(tmdb_id):
    """Mark a movie as watched."""
    movie = get_movie(tmdb_id)
    if movie is None:
        return {"error": "Movie not found"}, 404
    history.mark_watched(g.account["id"], tmdb_id)
    return {"watched": movie}, 201


@bp.delete("/watched/<int:tmdb_id>")
@login_required
def remove_watched(tmdb_id):
    """Unmark a watched movie."""
    if not history.unmark_watched(g.account["id"], tmdb_id):
        return {"error": "Movie is not in your watched list"}, 404
    return "", 204
