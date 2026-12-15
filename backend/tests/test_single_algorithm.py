"""Tests for the singleplayer winner-stays algorithm."""

import pytest

from app.matchup.algorithm import (
    initialize_game,
    get_current_matchup,
    record_choice,
)


# from seths tests so helpful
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


@pytest.fixture(name="movies")
def fixture_movies():
    """Create a pool of 21 unique movies for each test."""
    return [make_movie(i) for i in range(1, 22)]


def test_initialize_game(movies):
    """Initialize a game with 21 movies and 20 rounds."""
    state = initialize_game(movies)

    assert state["winner_id"] == 1
    assert state["challenger_id"] == 2
    assert state["remaining_ids"] == list(range(3, 22))
    assert state["eliminated_ids"] == []
    assert state["rounds_completed"] == 0
    assert state["total_rounds"] == 20
    assert state["completed"] is False


def test_current_matchup(movies):
    """Return the two movies in the current round."""
    state = initialize_game(movies)

    assert get_current_matchup(state) == [1, 2]


def test_winner_stays(movies):
    """The selected winner stays and faces a new challenger."""
    state = initialize_game(movies)

    record_choice(state, 1)

    assert get_current_matchup(state) == [1, 3]
    assert state["eliminated_ids"] == [2]
    assert state["rounds_completed"] == 1


def test_challenger_wins(movies):
    """The challenger becomes the winner when selected."""
    state = initialize_game(movies)

    record_choice(state, 2)

    assert get_current_matchup(state) == [2, 3]
    assert state["eliminated_ids"] == [1]


def test_round_progression(movies):
    """Each selection advances the game by one round."""
    state = initialize_game(movies)

    record_choice(state, 1)
    record_choice(state, 3)

    assert state["rounds_completed"] == 2
    assert get_current_matchup(state) == [3, 4]
    assert state["eliminated_ids"] == [2, 1]


def test_complete_game(movies):
    """The game finishes after exactly 20 selections."""
    state = initialize_game(movies)

    for _ in range(20):
        record_choice(state, state["winner_id"])

    assert state["completed"] is True
    assert state["rounds_completed"] == 20
    assert state["winner_id"] == 1
    assert state["challenger_id"] is None
    assert state["remaining_ids"] == []
    assert state["eliminated_ids"] == list(range(2, 22))
    assert get_current_matchup(state) is None


def test_extra_movies(movies):
    """Only the movies needed for the game are included."""
    pool = movies + [make_movie(22)]
    state = initialize_game(pool)

    assert len(state["remaining_ids"]) == 19
    assert 22 not in state["remaining_ids"]


def test_invalid_round_count(movies):
    """A game must have at least one round."""
    with pytest.raises(ValueError, match="At least one round"):
        initialize_game(movies, total_rounds=0)
