import random

import pytest

from engine.table import blind_seats, play_hand, split_pot


@pytest.mark.parametrize(
    "num_players, button, expected",
    [
        (2, 0, (0, 1, 0, 1)),
        (2, 1, (1, 0, 1, 0)),
        (3, 0, (1, 2, 0, 1)),
        (6, 4, (5, 0, 1, 5)),
    ],
)
def test_blind_seats(num_players, button, expected):
    assert blind_seats(num_players, button) == expected


def test_split_pot_single_winner():
    assert split_pot(300, ["b"], ["a", "b", "c"], 0) == [{"bot_id": "b", "amount": 300}]


def test_split_pot_odd_chip_goes_left_of_button():
    assert split_pot(25, ["b", "c"], ["a", "b", "c"], 1) == [
        {"bot_id": "c", "amount": 13},
        {"bot_id": "b", "amount": 12},
    ]


class NoShuffle:
    def shuffle(self, cards):
        pass


def passive(view):
    if view["options"]["can_check"]:
        return "check", 0, "checking"
    return "call", 0, "calling"


def fold_to_bets(view):
    if view["options"]["can_check"]:
        return "check", 0, "checking"
    return "fold", 0, "folding"


def shove(view):
    if view["options"]["can_raise"]:
        return "raise", view["options"]["max_raise_to"], "all in"
    if view["options"]["can_check"]:
        return "check", 0, "checking"
    return "call", 0, "calling"


def test_showdown_three_players():
    history, net = play_hand(["p0", "p1", "p2"], passive, NoShuffle(), 0, 1000, 20)
    assert history["hole_cards"]["p2"] == ["3s", "3h"]
    assert history["board"] == ["3d", "3c", "4s", "4h", "4d"]
    assert history["winners"] == [
        {"bot_id": "p2", "amount": 60, "hand": "four of a kind"}
    ]
    assert net == {"p0": -20, "p1": -20, "p2": 40}
    assert [a["action"] for a in history["actions"][:5]] == [
        "small_blind",
        "big_blind",
        "call",
        "call",
        "check",
    ]
    assert len(history["actions"]) == 14


def test_heads_up_split_pot():
    history, net = play_hand(["a", "b"], passive, NoShuffle(), 0, 1000, 20)
    assert history["actions"][0]["bot_id"] == "a"
    assert history["actions"][0]["action"] == "small_blind"
    assert [w["amount"] for w in history["winners"]] == [20, 20]
    assert net == {"a": 0, "b": 0}


def test_everyone_folds_to_big_blind():
    history, net = play_hand(["p0", "p1", "p2"], fold_to_bets, NoShuffle(), 0, 1000, 20)
    assert history["board"] == []
    assert history["winners"] == [{"bot_id": "p2", "amount": 30, "hand": None}]
    assert net == {"p0": 0, "p1": -10, "p2": 10}


def test_all_in_runs_out_the_board():
    history, net = play_hand(["p0", "p1", "p2"], shove, random.Random(3), 1, 1000, 20)
    assert history["button"] == "p1"
    assert len(history["board"]) == 5
    assert sum(w["amount"] for w in history["winners"]) == 3000
    assert sum(net.values()) == 0


def test_same_seed_same_hand():
    first = play_hand(["p0", "p1", "p2"], passive, random.Random(9), 2, 1000, 20)
    second = play_hand(["p0", "p1", "p2"], passive, random.Random(9), 2, 1000, 20)
    assert first == second


def test_bots_see_their_own_view():
    seen = []

    def record(view):
        seen.append(view)
        return passive(view)

    play_hand(["p0", "p1", "p2"], record, NoShuffle(), 0, 1000, 20)
    first = seen[0]
    assert first["bot_id"] == "p0"
    assert first["hole_cards"] == ["2s", "2h"]
    assert first["pot"] == 30
    assert first["options"]["to_call"] == 20
    assert first["seats_after_button"] == 0
