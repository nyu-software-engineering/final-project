"""Tests for the MongoDB movie cache (TMDB is faked)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.db import get_db
from app.movies import repository, source
from app.movies.source import TMDBNotFound


def make_movie(tmdb_id, title=None):
    """Build a movie in the app's shape."""
    return {
        "tmdb_id": tmdb_id,
        "title": title or f"Movie {tmdb_id}",
        "overview": "A movie.",
        "poster_url": None,
        "release_year": 2010,
        "rating": 7.0,
        "genre_ids": [27],
    }


class FakeClient:  # pylint: disable=too-few-public-methods
    """Serves movie details and records which ids were fetched."""

    def __init__(self, known):
        self.known = known
        self.fetched = []

    def movie(self, tmdb_id):
        """Return a known movie or raise TMDBNotFound."""
        self.fetched.append(tmdb_id)
        if tmdb_id not in self.known:
            raise TMDBNotFound(f"no movie {tmdb_id}")
        return make_movie(tmdb_id, self.known[tmdb_id])


@pytest.fixture(name="client_for")
def fixture_client_for(monkeypatch):
    """Install a fake TMDB client that knows the given ``{id: title}`` movies."""

    def install(known):
        fake = FakeClient(known)
        monkeypatch.setattr(source, "get_client", lambda: fake)
        return fake

    return install


@pytest.fixture(autouse=True)
def fixture_reset_genres():
    """Each test starts with an empty genre cache."""
    repository.clear_genre_cache()
    yield
    repository.clear_genre_cache()


def test_save_movies_upserts_by_tmdb_id(app):
    """Saving the same movie twice updates it instead of duplicating it."""
    with app.app_context():
        repository.save_movies([make_movie(1, "Old title")])
        repository.save_movies([make_movie(1, "New title")])

        documents = list(get_db().movies.find({"tmdb_id": 1}))
        assert len(documents) == 1
        assert documents[0]["title"] == "New title"
        assert "cached_at" in documents[0]


def test_get_movies_uses_cache_without_calling_tmdb(app, client_for):
    """Fresh cached movies are returned without any TMDB request."""
    fake = client_for({})
    with app.app_context():
        repository.save_movies([make_movie(1), make_movie(2)])
        movies = repository.get_movies([2, 1])

    assert [movie["tmdb_id"] for movie in movies] == [2, 1]
    assert "_id" not in movies[0]
    assert "cached_at" not in movies[0]
    assert not fake.fetched


def test_get_movies_fetches_and_caches_missing(app, client_for):
    """Missing movies are fetched once, then served from the cache."""
    fake = client_for({5: "Fetched"})
    with app.app_context():
        assert repository.get_movies([5])[0]["title"] == "Fetched"
        assert repository.get_movies([5])[0]["title"] == "Fetched"

    assert fake.fetched == [5]


def test_get_movies_refetches_stale_entries(app, client_for):
    """Movies older than the TTL are refreshed from TMDB."""
    fake = client_for({1: "Refreshed"})
    with app.app_context():
        repository.save_movies([make_movie(1, "Stale")])
        get_db().movies.update_one(
            {"tmdb_id": 1},
            {"$set": {"cached_at": datetime.now(UTC) - timedelta(days=30)}},
        )
        assert repository.get_movie(1)["title"] == "Refreshed"

    assert fake.fetched == [1]


def test_get_movies_skips_unknown_ids(app, client_for):
    """Ids TMDB doesn't know are left out instead of failing."""
    client_for({1: "Known"})
    with app.app_context():
        movies = repository.get_movies([1, 999])

    assert [movie["tmdb_id"] for movie in movies] == [1]


def test_get_movies_keeps_duplicate_ids_in_order(app, client_for):
    """Repeated ids come back repeated, but are fetched only once."""
    fake = client_for({1: "One"})
    with app.app_context():
        movies = repository.get_movies(["1", 1])

    assert [movie["tmdb_id"] for movie in movies] == [1, 1]
    assert fake.fetched == [1]


def test_get_movie_returns_none_for_unknown(app, client_for):
    """get_movie returns None when TMDB has no such movie."""
    client_for({})
    with app.app_context():
        assert repository.get_movie(404) is None


def test_get_genres_is_cached_in_memory(monkeypatch):
    """The genre list is fetched once and reused."""
    calls = []
    monkeypatch.setattr(
        source, "get_genres", lambda: calls.append(1) or [{"id": 27, "name": "Horror"}]
    )

    assert repository.get_genres() == [{"id": 27, "name": "Horror"}]
    assert repository.get_genres() == [{"id": 27, "name": "Horror"}]
    assert len(calls) == 1


def test_get_genres_refreshes_after_ttl(monkeypatch):
    """An expired genre list is fetched again."""
    calls = []
    monkeypatch.setattr(source, "get_genres", lambda: calls.append(1) or [])
    repository.get_genres()
    monkeypatch.setattr(repository, "GENRE_TTL_SECONDS", -1)
    repository.get_genres()

    assert len(calls) == 2


def test_get_movie_pool_caches_every_movie(app, monkeypatch):
    """Movies in a new pool are saved so later lookups skip TMDB."""
    pool = [make_movie(1), make_movie(2)]
    received = {}

    def fake_pool(genre_ids, count, exclude_ids):
        received.update(genre_ids=genre_ids, count=count, exclude_ids=exclude_ids)
        return pool

    monkeypatch.setattr(source, "get_movie_pool", fake_pool)
    with app.app_context():
        assert repository.get_movie_pool([27], count=2, exclude_ids=[9]) == pool
        assert get_db().movies.count_documents({}) == 2

    assert received == {"genre_ids": [27], "count": 2, "exclude_ids": [9]}
