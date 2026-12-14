"""Cache TMDB movies in MongoDB so the app doesn't refetch them."""

import time
from datetime import UTC, datetime, timedelta

from app.db import get_db
from app.movies import source
from app.movies.source import TMDBNotFound

# Movie details (ratings, posters) change slowly, so a week is fresh enough
MOVIE_TTL = timedelta(days=7)

# TMDB's genre list almost never changes; keep it in memory for a day
GENRE_TTL_SECONDS = 24 * 60 * 60
_genre_cache = {"genres": None, "fetched_at": 0.0}


def _fresh_since():
    """Return the oldest ``cached_at`` time that still counts as fresh."""
    return datetime.now(UTC) - MOVIE_TTL


def _public(document):
    """Strip MongoDB-only fields from a cached movie."""
    return {
        key: value for key, value in document.items() if key not in ("_id", "cached_at")
    }


def save_movies(movies):
    """Insert or refresh movies in the cache, keyed by ``tmdb_id``."""
    db = get_db()
    now = datetime.now(UTC)
    for movie in movies:
        db.movies.update_one(
            {"tmdb_id": movie["tmdb_id"]},
            {"$set": {**movie, "cached_at": now}},
            upsert=True,
        )


def get_movies(tmdb_ids):
    """Return movies for ``tmdb_ids`` in the same order.

    Fresh movies come from the cache; missing or stale ones are fetched from
    TMDB and cached. Ids TMDB doesn't know are left out.
    """
    tmdb_ids = [int(tmdb_id) for tmdb_id in tmdb_ids]
    db = get_db()
    cached = {
        document["tmdb_id"]: _public(document)
        for document in db.movies.find(
            {"tmdb_id": {"$in": tmdb_ids}, "cached_at": {"$gte": _fresh_since()}}
        )
    }

    missing = [tmdb_id for tmdb_id in dict.fromkeys(tmdb_ids) if tmdb_id not in cached]
    if missing:
        client = source.get_client()
        fetched = []
        for tmdb_id in missing:
            try:
                fetched.append(client.movie(tmdb_id))
            except TMDBNotFound:
                continue
        save_movies(fetched)
        cached.update({movie["tmdb_id"]: movie for movie in fetched})

    return [cached[tmdb_id] for tmdb_id in tmdb_ids if tmdb_id in cached]


def get_movie(tmdb_id):
    """Return one movie, or None if TMDB doesn't know it."""
    movies = get_movies([tmdb_id])
    return movies[0] if movies else None


def get_genres():
    """Return TMDB's genre list, refreshed at most once a day per process."""
    age = time.monotonic() - _genre_cache["fetched_at"]
    if _genre_cache["genres"] is None or age > GENRE_TTL_SECONDS:
        _genre_cache["genres"] = source.get_genres()
        _genre_cache["fetched_at"] = time.monotonic()
    return _genre_cache["genres"]


def clear_genre_cache():
    """Forget the cached genre list (used by tests)."""
    _genre_cache["genres"] = None
    _genre_cache["fetched_at"] = 0.0


def get_movie_pool(genre_ids, count=16, exclude_ids=()):
    """Build a random pool of movies for a session and cache every movie in it.

    Session code should call this (not ``source.get_movie_pool``) so later
    rounds and result pages can look movies up by ``tmdb_id``.
    """
    movies = source.get_movie_pool(genre_ids, count=count, exclude_ids=exclude_ids)
    save_movies(movies)
    return movies
