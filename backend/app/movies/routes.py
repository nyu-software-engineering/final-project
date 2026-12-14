"""HTTP routes for movie data."""

from flask import Blueprint

from app.movies import repository
from app.movies.source import TMDBError

bp = Blueprint("movies", __name__, url_prefix="/movies")


@bp.errorhandler(TMDBError)
def tmdb_unavailable(error):
    """Report TMDB failures as a bad gateway instead of a server crash."""
    return {"error": f"Movie data is unavailable: {error}"}, 502


@bp.get("/genres")
def genres():
    """List movie genres for the genre pickers."""
    return {"genres": repository.get_genres()}


@bp.get("/<int:tmdb_id>")
def movie(tmdb_id):
    """Return one movie's details."""
    found = repository.get_movie(tmdb_id)
    if found is None:
        return {"error": "Movie not found"}, 404
    return found
