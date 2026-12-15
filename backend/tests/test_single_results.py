"""Tests for the singleplayer results."""

import pytest

from app.matchup import results
from app.matchup.algorithm import initialize_game, record_choice
from tests.test_movies_repository import make_movie


@pytest.fixture(name="completed_state")
def fixture_completed_state():
    """Create a completed singleplayer game."""
    movies = [make_movie(i) for i in range(1, 22)]
    state = initialize_game(movies)

    for _ in range(20):
        record_choice(state, state["winner_id"])

    return state


def test_singleplayer_result(completed_state, monkeypatch):
    """Make sure the correct winning movie is returned."""
    winner = make_movie(1)

    monkeypatch.setattr(results, "get_movie", make_movie)

    result = results.get_singleplayer_result(completed_state)

    assert result["winner"] == winner
    assert result["rounds_completed"] == 20
    assert result["movies_considered"] == 21
    assert result["eliminated_ids"] == list(range(2, 22))


def test_incomplete_game():
    """Make sure results cannot be retrieved before the game ends."""
    movies = [make_movie(i) for i in range(1, 22)]
    state = initialize_game(movies)

    with pytest.raises(ValueError, match="Game is not completed"):
        results.get_singleplayer_result(state)


def test_winning_movie_not_found(completed_state, monkeypatch):
    """Handle the winning movie not being found."""
    monkeypatch.setattr(results, "get_movie", lambda movie_id: None)

    with pytest.raises(ValueError, match="Winning movie not found"):
        results.get_singleplayer_result(completed_state)


def test_eliminated_ids_are_copied(completed_state, monkeypatch):
    """Changing the result should not change the original game state."""
    monkeypatch.setattr(results, "get_movie", make_movie)

    result = results.get_singleplayer_result(completed_state)
    result["eliminated_ids"].clear()

    assert len(completed_state["eliminated_ids"]) == 20
