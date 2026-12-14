"""Tests for the TMDB movie source (no real network calls)."""

import random

import pytest
import requests

from app.movies import source
from app.movies.source import TMDBClient, TMDBError, TMDBNotFound, to_movie


class FakeResponse:  # pylint: disable=too-few-public-methods
    """Minimal stand-in for ``requests.Response``."""

    def __init__(self, body, status_code=200):
        self.body = body
        self.status_code = status_code

    def json(self):
        """Return the canned JSON body."""
        return self.body


class FakeSession:  # pylint: disable=too-few-public-methods
    """Records requests and serves fake discover pages."""

    def __init__(self, pages=None, total_pages=None, status_code=200, error=None):
        self.pages = pages or {}
        self.total_pages = total_pages if total_pages is not None else len(self.pages)
        self.status_code = status_code
        self.error = error
        self.calls = []

    def get(self, url, params=None, timeout=None):
        """Return a fake response for the requested TMDB endpoint."""
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        if self.error:
            raise self.error
        if url.endswith("/genre/movie/list"):
            return FakeResponse(
                {"genres": [{"id": 27, "name": "Horror"}]}, self.status_code
            )
        if "/movie/" in url and "/discover/" not in url:
            movie_id = int(url.rsplit("/", 1)[1])
            if movie_id == 404:
                return FakeResponse({"status_message": "not found"}, 404)
            details = make_result(movie_id)
            details["genres"] = [{"id": 27, "name": "Horror"}]
            del details["genre_ids"]
            return FakeResponse(details, self.status_code)
        page = params["page"]
        return FakeResponse(
            {
                "page": page,
                "results": self.pages.get(page, []),
                "total_pages": self.total_pages,
            },
            self.status_code,
        )


def make_result(movie_id, **overrides):
    """Build a TMDB discover result."""
    result = {
        "id": movie_id,
        "title": f"Movie {movie_id}",
        "overview": "A movie.",
        "poster_path": f"/poster{movie_id}.jpg",
        "release_date": "2010-07-16",
        "vote_average": 7.5,
        "genre_ids": [27],
    }
    result.update(overrides)
    return result


def make_pages(num_pages, per_page=20):
    """Build ``num_pages`` pages of unique results."""
    return {
        page: [make_result(page * 100 + i) for i in range(per_page)]
        for page in range(1, num_pages + 1)
    }


def make_client(session, seed=0):
    """Build a client with a fake session and deterministic randomness."""
    return TMDBClient("test-key", session=session, rng=random.Random(seed))


def test_client_requires_api_key():
    """A missing key fails fast with a clear error."""
    with pytest.raises(TMDBError, match="not configured"):
        TMDBClient("")


def test_client_defaults_to_real_session():
    """Without injected helpers the client builds its own session."""
    client = TMDBClient("test-key")
    assert isinstance(client.session, requests.Session)
    assert isinstance(client.rng, random.Random)


def test_genres_sends_api_key():
    """Genres come from TMDB's genre list endpoint with the key attached."""
    session = FakeSession()
    genres = make_client(session).genres()

    assert genres == [{"id": 27, "name": "Horror"}]
    assert session.calls[0]["params"]["api_key"] == "test-key"
    assert session.calls[0]["timeout"] == 10


def test_discover_builds_query():
    """Discover ORs the genres and filters adult and low-vote movies."""
    session = FakeSession(make_pages(1))
    make_client(session).discover([27, 35], page=3, sort_by="revenue.desc")

    params = session.calls[0]["params"]
    assert params["with_genres"] == "27|35"
    assert params["page"] == 3
    assert params["sort_by"] == "revenue.desc"
    assert params["include_adult"] == "false"
    assert params["vote_count.gte"] == source.MIN_VOTE_COUNT


def test_http_error_raises():
    """A non-200 response becomes a TMDBError."""
    session = FakeSession(status_code=401)
    with pytest.raises(TMDBError, match="HTTP 401"):
        make_client(session).genres()


def test_network_error_raises():
    """A connection failure becomes a TMDBError."""
    session = FakeSession(error=requests.ConnectionError("down"))
    with pytest.raises(TMDBError, match="Could not reach TMDB"):
        make_client(session).genres()


def test_movie_pool_returns_requested_count():
    """The pool has exactly ``count`` unique movies when TMDB has enough."""
    session = FakeSession(make_pages(10))
    pool = make_client(session).movie_pool([27], count=16)

    ids = [movie["tmdb_id"] for movie in pool]
    assert len(ids) == 16
    assert len(set(ids)) == 16


def test_movie_pool_skips_excluded_movies():
    """Excluded (e.g. watched) movies never appear in the pool."""
    session = FakeSession(make_pages(1, per_page=5))
    pool = make_client(session).movie_pool([27], count=5, exclude_ids=[100, 101])

    ids = {movie["tmdb_id"] for movie in pool}
    assert ids == {102, 103, 104}


def test_movie_pool_skips_duplicates_across_pages():
    """A movie that appears on two pages is only added once."""
    pages = {1: [make_result(1), make_result(2)], 2: [make_result(2), make_result(3)]}
    session = FakeSession(pages)
    pool = make_client(session).movie_pool([27], count=10)

    assert sorted(movie["tmdb_id"] for movie in pool) == [1, 2, 3]


def test_movie_pool_is_randomized():
    """Different seeds produce different pools for the same genre."""
    pools = {
        tuple(
            movie["tmdb_id"]
            for movie in make_client(FakeSession(make_pages(50)), seed).movie_pool(
                [27], count=16
            )
        )
        for seed in range(5)
    }
    assert len(pools) > 1


def test_movie_pool_limits_page_requests():
    """Paging stops after MAX_PAGE_REQUESTS even if the pool isn't full."""
    pages = {page: [make_result(page)] for page in range(1, 51)}
    session = FakeSession(pages)
    pool = make_client(session).movie_pool([27], count=100)

    assert len(session.calls) == source.MAX_PAGE_REQUESTS
    assert len(pool) == source.MAX_PAGE_REQUESTS


def test_movie_pool_caps_pages_at_tmdb_limit():
    """Random pages are never past TMDB's 500 page limit."""
    session = FakeSession(make_pages(1), total_pages=10_000)
    make_client(session).movie_pool([27], count=1000)

    assert all(call["params"]["page"] <= source.MAX_PAGE for call in session.calls)


def test_movie_pool_handles_no_results():
    """A search with no matches returns an empty pool."""
    session = FakeSession({}, total_pages=0)
    assert not make_client(session).movie_pool([27])


def test_to_movie_converts_fields():
    """TMDB results are converted to the app's movie shape."""
    movie = to_movie(make_result(27205, title="Inception"))

    assert movie == {
        "tmdb_id": 27205,
        "title": "Inception",
        "overview": "A movie.",
        "poster_url": "https://image.tmdb.org/t/p/w500/poster27205.jpg",
        "release_year": 2010,
        "rating": 7.5,
        "genre_ids": [27],
    }


def test_to_movie_handles_missing_fields():
    """Missing posters and dates become None instead of crashing."""
    movie = to_movie({"id": 1, "poster_path": None, "release_date": ""})

    assert movie["poster_url"] is None
    assert movie["release_year"] is None
    assert movie["genre_ids"] == []


def test_app_helpers_use_configured_key(app, monkeypatch):
    """get_genres and get_movie_pool read the key from the Flask config."""
    session = FakeSession(make_pages(1, per_page=3))
    monkeypatch.setattr(source.requests, "Session", lambda: session)
    app.config["TMDB_API_KEY"] = "configured-key"

    with app.app_context():
        assert source.get_genres() == [{"id": 27, "name": "Horror"}]
        pool = source.get_movie_pool([27], count=2, exclude_ids=[100])

    assert len(pool) == 2
    assert all(movie["tmdb_id"] != 100 for movie in pool)
    assert all(call["params"]["api_key"] == "configured-key" for call in session.calls)


def test_movie_details_are_converted():
    """Movie details list genre objects, which become genre ids."""
    session = FakeSession()
    movie = make_client(session).movie(27205)

    assert session.calls[0]["url"].endswith("/movie/27205")
    assert movie["tmdb_id"] == 27205
    assert movie["genre_ids"] == [27]


def test_movie_not_found_raises():
    """A 404 from TMDB raises TMDBNotFound, a kind of TMDBError."""
    with pytest.raises(TMDBNotFound):
        make_client(FakeSession()).movie(404)
    assert issubclass(TMDBNotFound, TMDBError)
