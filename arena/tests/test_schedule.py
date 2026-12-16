import pytest

from arena.schedule import schedule

FOUR = ["a", "b", "c", "d"]


def test_two_bots_play_once_with_tournament_seed():
    assert schedule(["a", "b"], 42) == [{"bot_ids": ["a", "b"], "seed": 42}]


def test_every_pair_plays_exactly_once():
    pairs = [frozenset(match["bot_ids"]) for match in schedule(FOUR, 0)]
    assert len(pairs) == 6
    assert len(set(pairs)) == 6


def test_no_bot_plays_itself():
    assert all(len(set(match["bot_ids"])) == 2 for match in schedule(FOUR, 0))


def test_each_bot_plays_every_other_bot():
    matches = schedule(FOUR, 0)
    for bot in FOUR:
        assert sum(bot in match["bot_ids"] for match in matches) == len(FOUR) - 1


def test_match_seed_is_tournament_seed_plus_pair_index():
    assert [match["seed"] for match in schedule(FOUR, 100)] == [
        100,
        101,
        102,
        103,
        104,
        105,
    ]


def test_order_is_fixed():
    matches = schedule(FOUR, 0)
    assert matches[0]["bot_ids"] == ["a", "b"]
    assert matches[-1]["bot_ids"] == ["c", "d"]
    assert schedule(FOUR, 0) == matches


def test_fewer_than_two_bots_is_an_error():
    with pytest.raises(ValueError, match="at least 2"):
        schedule(["a"], 0)


def test_duplicate_bots_are_an_error():
    with pytest.raises(ValueError, match="unique"):
        schedule(["a", "b", "a"], 0)
