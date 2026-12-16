import pytest

from engine.evaluator import best_hand, find_winners, hand_name, score_five


@pytest.mark.parametrize(
    "cards, expected",
    [
        (["9h", "Th", "Jh", "Qh", "Kh"], (8, 13)),
        (["Ah", "2h", "3h", "4h", "5h"], (8, 5)),
        (["7s", "7h", "7d", "7c", "2s"], (7, 7, 2)),
        (["Ks", "Kh", "Kd", "3c", "3s"], (6, 13, 3)),
        (["2h", "7h", "9h", "Jh", "Kh"], (5, 13, 11, 9, 7, 2)),
        (["5s", "6h", "7d", "8c", "9s"], (4, 9)),
        (["As", "2h", "3d", "4c", "5s"], (4, 5)),
        (["Qs", "Qh", "Qd", "9c", "2s"], (3, 12, 9, 2)),
        (["Js", "Jh", "4d", "4c", "As"], (2, 11, 4, 14)),
        (["Ts", "Th", "8d", "5c", "2s"], (1, 10, 8, 5, 2)),
        (["As", "Jh", "8d", "5c", "2s"], (0, 14, 11, 8, 5, 2)),
    ],
)
def test_score_five(cards, expected):
    assert score_five(cards) == expected


def test_wrap_around_is_not_a_straight():
    assert score_five(["Qs", "Kh", "Ad", "2c", "3s"])[0] == 0


def test_kicker_breaks_tie():
    assert score_five(["As", "Ad", "Kc", "7h", "2s"]) > score_five(
        ["Ah", "Ac", "Qd", "7s", "2h"]
    )


def test_wheel_is_lowest_straight():
    assert score_five(["2s", "3h", "4d", "5c", "6s"]) > score_five(
        ["As", "2h", "3d", "4c", "5s"]
    )


def test_best_hand_finds_royal_flush_in_seven():
    assert best_hand(["Ah", "Kh", "Qh", "Jh", "Th", "2c", "3d"]) == (8, 14)


def test_best_hand_prefers_flush_over_straight():
    score = best_hand(["2h", "3h", "4h", "5c", "6h", "9h", "Kd"])
    assert hand_name(score) == "flush"


def test_board_can_play():
    assert best_hand(["2c", "3d", "Ts", "Js", "Qs", "Ks", "As"]) == (8, 14)


def test_best_hand_needs_five_to_seven_cards():
    with pytest.raises(ValueError):
        best_hand(["As", "Kd", "Qh", "Jc"])


def test_find_winners_single():
    winners, score = find_winners(
        {"b1": ["As", "Ad"], "b2": ["Kc", "Kd"]},
        ["2h", "7s", "9c", "Jd", "3h"],
    )
    assert winners == ["b1"]
    assert hand_name(score) == "pair"


def test_find_winners_split_pot():
    winners, score = find_winners(
        {"b1": ["2c", "3d"], "b2": ["4c", "5d"]},
        ["Ts", "Js", "Qs", "Ks", "As"],
    )
    assert winners == ["b1", "b2"]
    assert score == (8, 14)
