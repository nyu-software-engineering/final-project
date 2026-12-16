from collections import Counter

import pytest

from engine.opponent import adapted_sliders, record_hand, table_read, tendencies
from engine.validate import SLIDER_KEYS


def hand(*moves):
    return {"actions": [{"bot_id": bot, "action": action} for bot, action in moves]}


def test_counts_each_bots_actions():
    stats = record_hand(
        {},
        hand(("a", "small_blind"), ("b", "big_blind"), ("a", "raise"), ("b", "fold")),
    )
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


FOLDY_TABLE = {"a": Counter({"fold": 9, "call": 1, "check": 7, "bet": 3})}
AGGRESSIVE_TABLE = {"a": Counter({"fold": 1, "call": 5, "raise": 4, "bet": 10})}


def sliders(**changes):
    base = {key: 0.5 for key in SLIDER_KEYS}
    base.update(changes)
    return base


def test_no_adapt_ignores_opponents():
    bot = sliders(adapt=0.0)
    assert adapted_sliders(bot, FOLDY_TABLE, "me") == bot


def test_no_read_leaves_sliders_alone():
    bot = sliders(adapt=1.0)
    assert adapted_sliders(bot, {}, "me") == bot


def test_bluffs_more_against_folders():
    tuned = adapted_sliders(sliders(adapt=1.0), FOLDY_TABLE, "me")
    assert tuned["bluff"] == pytest.approx(1.0)
    assert tuned["tightness"] == pytest.approx(0.65)


def test_calls_lighter_against_aggression():
    tuned = adapted_sliders(sliders(adapt=0.5), AGGRESSIVE_TABLE, "me")
    assert tuned["bluff"] == pytest.approx(0.35)
    assert tuned["tightness"] == pytest.approx(0.3)


def test_adapted_sliders_stay_in_range():
    tuned = adapted_sliders(sliders(adapt=1.0, bluff=0.8), FOLDY_TABLE, "me")
    assert tuned["bluff"] == 1.0


def test_original_sliders_not_changed():
    bot = sliders(adapt=1.0)
    adapted_sliders(bot, FOLDY_TABLE, "me")
    assert bot["bluff"] == 0.5
