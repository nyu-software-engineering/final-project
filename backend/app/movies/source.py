"""Fetch randomized movie candidates from the TMDB API."""

import random

import requests
from flask import current_app

API_URL = "https://api.themoviedb.org/3"
POSTER_URL = "https://image.tmdb.org/t/p/w500"

# TMDB only serves the first 500 pages of any discover query
MAX_PAGE = 500

# Skip obscure movies with too few ratings to be meaningful
MIN_VOTE_COUNT = 200

# Rotating the sort order changes which movies land on each page
SORT_OPTIONS = (
    "popularity.desc",
    "vote_average.desc",
    "vote_count.desc",
    "revenue.desc",
    "primary_release_date.desc",
)

# Stop paging after this many requests so one call can't run forever
MAX_PAGE_REQUESTS = 8


class TMDBError(Exception):
    """Raised when TMDB cannot be reached or returns an error."""


class TMDBNotFound(TMDBError):
    """Raised when TMDB has no record of the requested item."""


class TMDBClient:
    """Small wrapper around the TMDB v3 API."""

    def __init__(self, api_key, session=None, rng=None, timeout=10):
        if not api_key:
            raise TMDBError("TMDB_API_KEY is not configured")
        self.api_key = api_key
        self.session = session or requests.Session()
        self.rng = rng or random.Random()
        self.timeout = timeout

    def _get(self, path, **params):
        """Send a GET request to TMDB and return the decoded JSON body."""
        params["api_key"] = self.api_key
        try:
            response = self.session.get(
                f"{API_URL}{path}", params=params, timeout=self.timeout
            )
        except requests.RequestException as error:
            raise TMDBError(f"Could not reach TMDB: {error}") from error

        if response.status_code == 404:
            raise TMDBNotFound(f"TMDB has no {path}")
        if response.status_code != 200:
            raise TMDBError(f"TMDB returned HTTP {response.status_code}")
        return response.json()

    def genres(self):
        """Return the list of movie genres as ``[{"id": ..., "name": ...}]``."""
        return self._get("/genre/movie/list", language="en-US")["genres"]

    def movie(self, tmdb_id):
        """Return one movie's details, converted with ``to_movie``."""
        return to_movie(self._get(f"/movie/{int(tmdb_id)}", language="en-US"))

    def discover(self, genre_ids, page=1, sort_by="popularity.desc"):
        """Return one page of discover results for any of the given genres."""
        return self._get(
            "/discover/movie",
            with_genres="|".join(str(genre) for genre in genre_ids),
            sort_by=sort_by,
            page=page,
            include_adult="false",
            language="en-US",
            **{"vote_count.gte": MIN_VOTE_COUNT},
        )

    def movie_pool(self, genre_ids, count=16, exclude_ids=()):
        """Return ``count`` random movies matching any of ``genre_ids``.

        Movies whose TMDB id is in ``exclude_ids`` (e.g. already watched) are
        skipped. Fewer than ``count`` movies are returned only if TMDB runs out.
        """
        excluded = set(exclude_ids)
        sort_by = self.rng.choice(SORT_OPTIONS)

        # The first request tells us how many pages exist for this search
        first = self.discover(genre_ids, page=1, sort_by=sort_by)
        last_page = min(first.get("total_pages", 1), MAX_PAGE)

        pages = list(range(2, last_page + 1))
        self.rng.shuffle(pages)
        pages = [1] + pages[: MAX_PAGE_REQUESTS - 1]

        # Start from a random page rather than always page 1
        if len(pages) > 1:
            pages[0], pages[1] = pages[1], pages[0]

        pool = {}
        for page in pages:
            data = first if page == 1 else self.discover(genre_ids, page, sort_by)
            results = list(data.get("results", []))
            self.rng.shuffle(results)
            for result in results:
                if result["id"] not in excluded and result["id"] not in pool:
                    pool[result["id"]] = to_movie(result)
            if len(pool) >= count:
                break

        movies = list(pool.values())
        self.rng.shuffle(movies)
        return movies[:count]


def to_movie(result):
    """Convert a TMDB result into the movie shape used across the app."""
    poster_path = result.get("poster_path")
    release_date = result.get("release_date") or ""
    return {
        "tmdb_id": result["id"],
        "title": result.get("title", ""),
        "overview": result.get("overview", ""),
        "poster_url": f"{POSTER_URL}{poster_path}" if poster_path else None,
        "release_year": int(release_date[:4]) if release_date[:4].isdigit() else None,
        "rating": result.get("vote_average"),
        # discover results list genre ids; movie details list genre objects
        "genre_ids": result.get("genre_ids")
        or [genre["id"] for genre in result.get("genres", [])],
    }


def get_client():
    """Return a TMDB client using the app's configured API key."""
    return TMDBClient(current_app.config["TMDB_API_KEY"])


def get_genres():
    """Return TMDB's list of movie genres."""
    return get_client().genres()


def get_movie_pool(genre_ids, count=16, exclude_ids=()):
    """Return ``count`` random movies for the given genres.

    This is the entry point session code should call to build a bracket.
    """
    return get_client().movie_pool(genre_ids, count=count, exclude_ids=exclude_ids)
