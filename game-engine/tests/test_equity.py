import random

import pytest

from engine.equity import chen_score, estimate_equity, preflop_strength


@pytest.mark.parametrize(
    "hole, expected",
    [
        (["As", "Ah"], 20),
        (["2s", "2h"], 5),
        (["9s", "9h"], 9),
        (["As", "Ks"], 12),
        (["Ah", "Kd"], 10),
        (["Js", "Ts"], 9),
        (["7h", "2d"], -1),
    ],
)
def test_chen_score(hole, expected):
    assert chen_score(hole) == expected


def test_preflop_strength_is_between_0_and_1():
    assert preflop_strength(["As", "Ah"]) == 1.0
    assert preflop_strength(["7h", "2d"]) == 0.0


def test_better_hands_are_stronger():
    assert (
        preflop_strength(["As", "Ks"])
        > preflop_strength(["Ah", "Kd"])
        > preflop_strength(["9h", "4c"])
    )


def test_made_royal_flush_always_wins():
    board = ["Qh", "Jh", "Th", "2c", "3d"]
    assert estimate_equity(["Ah", "Kh"], board, 2, random.Random(1), trials=20) == 1.0


def test_board_royal_flush_splits_evenly():
    board = ["Ah", "Kh", "Qh", "Jh", "Th"]
    assert estimate_equity(["2c", "3d"], board, 1, random.Random(1), trials=20) == 0.5
    assert estimate_equity(
        ["2c", "3d"], board, 2, random.Random(1), trials=20
    ) == pytest.approx(1 / 3)


def test_aces_beat_one_random_hand_most_of_the_time():
    equity = estimate_equity(["As", "Ah"], [], 1, random.Random(5), trials=300)
    assert 0.75 < equity < 0.95


def test_more_opponents_lowers_equity():
    rng_a, rng_b = random.Random(7), random.Random(7)
    heads_up = estimate_equity(["As", "Ah"], [], 1, rng_a, trials=300)
    four_way = estimate_equity(["As", "Ah"], [], 3, rng_b, trials=300)
    assert four_way < heads_up


def test_same_seed_same_estimate():
    flop = ["9s", "7h", "2c"]
    first = estimate_equity(["Ks", "Kd"], flop, 2, random.Random(3))
    second = estimate_equity(["Ks", "Kd"], flop, 2, random.Random(3))
    assert first == second


def test_needs_an_opponent():
    with pytest.raises(ValueError):
        estimate_equity(["As", "Ah"], [], 0, random.Random(1))
