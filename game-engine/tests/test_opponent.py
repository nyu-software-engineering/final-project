from collections import Counter

import pytest

from engine.opponent import record_hand, table_read, tendencies
def hand(*moves):
    return {"actions": [{"bot_id": bot, "action": action} for bot, action in moves]}


def test_counts_each_bots_actions():
    stats = record_hand({}, hand(("a", "small_blind"), ("b", "big_blind"), ("a", "raise"), ("b", "fold")))
    assert stats["a"]["raise"] == 1
    assert stats["b"]["fold"] == 1
    assert stats["b"]["call"] == 0


def test_counts_add_up_across_hands():
    stats = record_hand({}, hand(("a", "call")))
    stats = record_hand(stats, hand(("a", "call"), ("a", "bet")))
    assert stats["a"]["call"] == 2
    assert stats["a"]["bet"] == 1



def test_too_few_actions_gives_no_read():
    assert tendencies(Counter(fold=3, call=2)) is None


def test_blinds_do_not_count_as_actions():
    assert tendencies(Counter(small_blind=50, call=2)) is None


def test_fold_rate_and_aggression():
    read = tendencies(Counter({"fold": 6, "call": 2, "raise": 2, "check": 5, "bet": 5}))
    assert read["fold_rate"] == pytest.approx(0.6)
    assert read["aggression"] == pytest.approx(0.35)


def test_never_faced_a_bet():
    read = tendencies(Counter(check=12))
    assert read == {"fold_rate": 0.0, "aggression": 0.0}


def test_table_read_skips_self_and_unknown_bots():
    stats = {
        "me": Counter(fold=20),
        "a": Counter({"fold": 6, "call": 4, "bet": 10}),
        "b": Counter({"fold": 2, "call": 8, "check": 10}),
        "new": Counter(call=1),
    }
    read = table_read(stats, "me")
    assert read["fold_rate"] == pytest.approx(0.4)
    assert read["aggression"] == pytest.approx(0.25)


def test_no_read_without_data():
    assert table_read({"me": Counter(fold=20)}, "me") is None