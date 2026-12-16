"""Tests for the shared this-or-that game helper."""

import pytest

from app.matchup.algorithm import TOTAL_ROUNDS
from app.sessions import gameplay

MOVIE_IDS = list(range(101, 101 + TOTAL_ROUNDS + 1))


@pytest.fixture(autouse=True)
def fixture_movie_details(monkeypatch):
    """Look up movie details without TMDB or a database."""
    monkeypatch.setattr(
        gameplay,
        "get_movies",
        lambda ids: [{"tmdb_id": i, "title": f"Movie {i}"} for i in ids],
    )


def test_new_game_uses_jades_algorithm():
    """A new game starts at round 0 with the first two movies facing off."""
    state = gameplay.new_game(MOVIE_IDS)
    assert state["winner_id"] == 101
    assert state["challenger_id"] == 102
    assert state["rounds_completed"] == 0
    assert state["total_rounds"] == TOTAL_ROUNDS
    assert state["completed"] is False


def test_matchup_view_shows_both_movies():
    """The view has round info and both movies' details."""
    view = gameplay.matchup_view(gameplay.new_game(MOVIE_IDS))
    assert view["round"] == 1
    assert view["rounds_completed"] == 0
    assert view["total_rounds"] == TOTAL_ROUNDS
    assert view["completed"] is False
    assert [movie["title"] for movie in view["movies"]] == ["Movie 101", "Movie 102"]


def test_play_records_pick_without_changing_original():
    """Picking returns a new state; the old one is left alone."""
    state = gameplay.new_game(MOVIE_IDS)
    new_state = gameplay.play(state, 102, 1)

    assert new_state["winner_id"] == 102
    assert new_state["challenger_id"] == 103
    assert new_state["eliminated_ids"] == [101]
    assert new_state["rounds_completed"] == 1
    assert state["rounds_completed"] == 0
    assert not state["eliminated_ids"]


def test_play_accepts_ids_sent_as_text():
    """Form values arrive as text, so "102" and "1" work too."""
    assert gameplay.play(gameplay.new_game(MOVIE_IDS), "102", "1")["winner_id"] == 102


def test_play_rejects_movie_not_shown():
    """Only the two movies on screen can be picked."""
    with pytest.raises(gameplay.InvalidChoice):
        gameplay.play(gameplay.new_game(MOVIE_IDS), 115, 1)


@pytest.mark.parametrize("movie_id, round_number", [(None, 1), ("abc", 1), (101, None)])
def test_play_rejects_bad_values(movie_id, round_number):
    """Missing or non-number values are refused."""
    with pytest.raises(gameplay.InvalidChoice):
        gameplay.play(gameplay.new_game(MOVIE_IDS), movie_id, round_number)


def test_play_rejects_old_round():
    """A second click for a round already played is refused."""
    state = gameplay.play(gameplay.new_game(MOVIE_IDS), 101, 1)
    with pytest.raises(gameplay.StaleRound) as caught:
        gameplay.play(state, 101, 1)
    assert caught.value.status == 409


def test_full_game_finishes_with_a_winner():
    """After 20 picks the game is over and the view has no movies."""
    state = gameplay.new_game(MOVIE_IDS)
    for round_number in range(1, TOTAL_ROUNDS + 1):
        state = gameplay.play(state, state["winner_id"], round_number)

    assert state["completed"] is True
    assert state["winner_id"] == 101
    view = gameplay.matchup_view(state)
    assert view["completed"] is True
    assert not view["movies"]
    assert view["round"] == TOTAL_ROUNDS


def test_play_after_game_over():
    """No picks after the last round."""
    state = gameplay.new_game(MOVIE_IDS)
    for round_number in range(1, TOTAL_ROUNDS + 1):
        state = gameplay.play(state, state["winner_id"], round_number)
    with pytest.raises(gameplay.GameOver):
        gameplay.play(state, 101, TOTAL_ROUNDS + 1)
