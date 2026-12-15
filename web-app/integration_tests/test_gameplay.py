"""Verify run ownership, concurrency and aggregation against MongoDB."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from bson import ObjectId

from data.errors import RunConflictError, RunNotFoundError, UserNotFoundError
from data.leaderboard import get_leaderboard
from data.progress import get_player_progress
from data.runs import complete_run, create_run, get_game_history, get_run
from data.users import create_user


def start(db, owner):
    """Start a deterministic game and return its unique session ID."""
    return create_run(db, owner, 42, "1", "level-1-42")["_id"]


def result(score):
    """Use fixed rewards to make accidental double counting visible."""
    return {"score": score, "bananas_collected": 3, "xp_awarded": 10}


def test_history_and_ownership(db, player):
    """Only completed games belonging to the requested player appear."""
    other = create_user(db, "Bob", "bob@example.com", "test-hash")["_id"]
    run = start(db, player)
    assert get_run(db, run, other) is None
    with pytest.raises(RunNotFoundError):
        complete_run(db, run, other, result(40))
    assert get_run(db, run, player)["status"] == "active"
    assert not get_game_history(db, player)
    complete_run(db, run, player, result(40))
    start(db, player)
    assert [row["_id"] for row in get_game_history(db, player)] == [run]
    assert not get_game_history(db, other)


def test_progress_and_ranking(db, player):
    """Distinguish zero from no score and break ties by normalized username."""
    bob = create_user(db, "Bob", "bob@example.com", "test-hash")["_id"]
    assert get_player_progress(db, player) == {
        "games_played": 0,
        "total_bananas": 0,
        "total_xp": 0,
        "personal_best": None,
    }
    complete_run(db, start(db, player), player, result(0))
    assert get_player_progress(db, player)["personal_best"] == 0
    complete_run(db, start(db, bob), bob, result(80))
    assert get_leaderboard(db, 1) == [{"username": "Bob", "personal_best": 80}]
    complete_run(db, start(db, player), player, result(80))
    start(db, player)
    assert get_player_progress(db, player) == {
        "games_played": 2,
        "total_bananas": 6,
        "total_xp": 20,
        "personal_best": 80,
    }
    assert get_leaderboard(db) == [
        {"username": "Ada", "personal_best": 80},
        {"username": "Bob", "personal_best": 80},
    ]
    assert len(get_game_history(db, player, limit=1)) == 1


@pytest.mark.parametrize("identical", [True, False])
def test_concurrent_completion(db, player, identical):
    """Race ten submissions and require exactly one stored award."""
    run = start(db, player)
    barrier = Barrier(10, timeout=15)

    def submit(index):
        barrier.wait()
        try:
            return complete_run(db, run, player, result(50 if identical else index))
        except RunConflictError:
            return None

    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(submit, range(10)))
    accepted = [row for row in responses if row is not None]
    assert len(accepted) == (10 if identical else 1)
    stored = get_run(db, run, player)
    assert all(row == stored for row in accepted)
    assert stored["status"] == "completed"
    assert stored["result"] in [result(50 if identical else i) for i in range(10)]
    assert get_player_progress(db, player)["total_xp"] == 10
    assert len(get_game_history(db, player)) == 1


def test_unknown_player(db):
    """Missing users cannot start games or receive progress."""
    missing = ObjectId()
    with pytest.raises(UserNotFoundError):
        start(db, missing)
    with pytest.raises(UserNotFoundError):
        get_player_progress(db, missing)
