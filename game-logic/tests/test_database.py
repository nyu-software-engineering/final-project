"""Tests for the database helpers."""

import pytest
import database


def test_create_and_get_game(fake_db):
    """A saved game loads back without its database id"""
    state = {"day": 1, "status": "active"}
    game_id = database.create_game(state)
    assert database.get_game(game_id) == state
    assert "_id" not in state  # Original dict is left alone
    assert fake_db[database.GAMES].count_documents({}) == 1


@pytest.mark.usefixtures("fake_db")
def test_get_game_unknown_or_invalid_id():
    """Ids that don't exist or aren't valid give None"""
    assert database.get_game("0" * 24) is None
    assert database.get_game("not-an-id") is None


@pytest.mark.usefixtures("fake_db")
def test_save_game_replaces_the_state():
    """Saving overwrites the stored game, and reports whether it existed"""
    game_id = database.create_game({"day": 1})
    assert database.save_game(game_id, {"day": 2}) is True
    assert database.get_game(game_id) == {"day": 2}
    assert database.save_game("0" * 24, {"day": 3}) is False
    assert database.save_game("not-an-id", {"day": 3}) is False


def test_top_scores(fake_db):
    """Only finished games with initials count, best first, earliest wins ties"""
    fake_db[database.GAMES].insert_many(
        [
            {"status": "finished", "player": "AAA", "score": 50},
            {"status": "finished", "player": "BBB", "score": 90},
            {"status": "finished", "player": "CCC", "score": 50},
            {"status": "finished", "player": None, "score": 999},  # No initials yet
            {"status": "active", "player": "DDD", "score": 999},  # Still playing
        ]
    )
    scores = database.top_scores()
    assert [entry["player"] for entry in scores] == ["BBB", "AAA", "CCC"]
    assert scores[0] == {"player": "BBB", "score": 90}
    assert len(database.top_scores(limit=1)) == 1
