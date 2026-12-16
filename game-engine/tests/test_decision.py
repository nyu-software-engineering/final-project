import random

import pytest

from engine.decision import (
    bluff_chance,
    continue_line,
    decide,
    hand_strength,
    invested,
    lateness,
    position_discount,
    raise_line,
    raise_size,
    stubborn_discount,
)
from engine.validate import SLIDER_KEYS

ROYAL_BOARD = ["Ah", "Kh", "Qh", "Jh", "Th"]


def sliders(**changes):
    base = {key: 0.5 for key in SLIDER_KEYS}
    base.update(bluff=0.0, stubbornness=0.0, position=0.0)
    base.update(changes)
    return base


def make_view(
    hole,
    board=(),
    street="preflop",
    to_call=20,
    pot=30,
    can_raise=True,
    min_raise_to=40,
    max_raise_to=1000,
    players_in=3,
    seats_after_button=0,
    num_players=3,
    actions=(),
):
    return {
        "bot_id": "me",
        "hole_cards": list(hole),
        "board": list(board),
        "street": street,
        "pot": pot,
        "options": {
            "to_call": to_call,
            "can_check": to_call == 0,
            "can_raise": can_raise,
            "min_raise_to": min_raise_to if can_raise else 0,
            "max_raise_to": max_raise_to if can_raise else 0,
        },
        "big_blind": 20,
        "players_in": players_in,
        "num_players": num_players,
        "seats_after_button": seats_after_button,
        "actions": list(actions),
    }


def test_preflop_strength_used_before_flop():
    assert hand_strength(make_view(["As", "Ah"]), random.Random(1), 10) == 1.0


def test_equity_used_after_flop():
    view = make_view(["2c", "3d"], ROYAL_BOARD, street="river", players_in=2)
    assert hand_strength(view, random.Random(1), 10) == 0.5


def test_tighter_bots_need_stronger_hands():
    view = make_view(["9h", "8h"])
    assert continue_line(view, sliders(tightness=1)) > continue_line(
        view, sliders(tightness=0)
    )


def test_bigger_preflop_bets_need_stronger_hands():
    small = continue_line(make_view(["9h", "8h"], to_call=20), sliders())
    big = continue_line(make_view(["9h", "8h"], to_call=600), sliders())
    assert big > small


def test_postflop_line_follows_pot_odds():
    view = make_view(["2c", "3d"], ROYAL_BOARD, street="river", to_call=300, pot=100)
    assert continue_line(view, sliders()) == 0.75


def test_aggressive_bots_raise_lighter():
    assert raise_line(sliders(aggression=1)) < raise_line(sliders(aggression=0))


def test_bet_size_scales_with_pot():
    view = make_view(["As", "Ah"])
    assert raise_size(view, sliders(bet_size=0)) == 50
    assert raise_size(view, sliders(bet_size=1)) == 77


def test_raise_size_capped_at_stack():
    view = make_view(["As", "Ah"], max_raise_to=60)
    assert raise_size(view, sliders(bet_size=1)) == 60


@pytest.mark.parametrize("tightness, expected", [(0.0, "call"), (0.9, "fold")])
def test_tightness_decides_whether_to_play(tightness, expected):
    action, _, _ = decide(
        make_view(["9h", "8h"]), sliders(tightness=tightness), random.Random(1)
    )
    assert action == expected


@pytest.mark.parametrize("aggression, expected", [(1.0, "raise"), (0.0, "call")])
def test_aggression_decides_whether_to_raise(aggression, expected):
    action, _, _ = decide(
        make_view(["As", "Ks"]), sliders(aggression=aggression), random.Random(1)
    )
    assert action == expected


def test_raise_uses_bet_size():
    action, raise_to, reason = decide(
        make_view(["As", "Ah"]), sliders(bet_size=0), random.Random(1)
    )
    assert (action, raise_to) == ("raise", 50)
    assert "raising to 50" in reason


def test_checks_when_free_and_weak():
    action, _, reason = decide(
        make_view(["7h", "2d"], to_call=0), sliders(), random.Random(1)
    )
    assert action == "check"
    assert "checking" in reason


def test_calls_when_raising_not_allowed():
    action, _, _ = decide(
        make_view(["As", "Ah"], can_raise=False), sliders(), random.Random(1)
    )
    assert action == "call"


def test_folds_split_pot_to_big_bet_but_calls_small_one():
    big = make_view(
        ["2c", "3d"], ROYAL_BOARD, street="river", to_call=300, pot=100, players_in=2
    )
    small = make_view(
        ["2c", "3d"], ROYAL_BOARD, street="river", to_call=10, pot=100, players_in=2
    )
    assert decide(big, sliders(), random.Random(1), trials=10)[0] == "fold"
    assert decide(small, sliders(), random.Random(1), trials=10)[0] == "call"


def test_raises_the_nuts_on_the_river():
    view = make_view(
        ["Ah", "Kh"], ["Qh", "Jh", "Th", "2c", "3d"], street="river", to_call=0, pot=100
    )
    assert (
        decide(view, sliders(aggression=0), random.Random(1), trials=10)[0] == "raise"
    )


@pytest.mark.parametrize(
    "seat, players, expected",
    [(0, 6, 1.0), (1, 6, 0.0), (3, 6, 0.4), (0, 2, 1.0), (1, 2, 0.0)],
)
def test_lateness(seat, players, expected):
    view = make_view(["As", "Ah"], seats_after_button=seat, num_players=players)
    assert lateness(view) == pytest.approx(expected)


@pytest.mark.parametrize("seat, expected", [(0, "call"), (1, "fold")])
def test_position_loosens_late_play(seat, expected):
    view = make_view(["9h", "8h"], seats_after_button=seat, num_players=6)
    action, _, _ = decide(view, sliders(tightness=0.85, position=1), random.Random(1))
    assert action == expected


def test_position_slider_off_ignores_seat():
    view = make_view(["As", "Ah"], seats_after_button=0)
    assert position_discount(view, sliders(position=0)) == 0


def mine(amount):
    return {
        "street": "flop",
        "bot_id": "me",
        "action": "call",
        "amount": amount,
        "reason": "",
    }


def test_invested_counts_only_own_chips():
    other = {
        "street": "flop",
        "bot_id": "x",
        "action": "bet",
        "amount": 500,
        "reason": "",
    }
    view = make_view(["As", "Ah"], actions=[mine(20), other, mine(80)])
    assert invested(view) == 100


@pytest.mark.parametrize("stubbornness, expected", [(1.0, "call"), (0.0, "fold")])
def test_stubborn_bots_call_once_invested(stubbornness, expected):
    view = make_view(
        ["2c", "3d"],
        ROYAL_BOARD,
        street="river",
        to_call=700,
        pot=600,
        players_in=2,
        actions=[mine(500)],
    )
    action, _, _ = decide(
        view, sliders(stubbornness=stubbornness), random.Random(1), trials=10
    )
    assert action == expected


def test_no_stubbornness_before_investing():
    view = make_view(["2c", "3d"], to_call=200)
    assert stubborn_discount(view, sliders(stubbornness=1)) == 0.0


class FixedRoll(random.Random):
    def __init__(self, roll):
        super().__init__(0)
        self.roll = roll

    def random(self):
        return self.roll


def test_bluff_chance_halved_facing_bet():
    assert bluff_chance(
        make_view(["7h", "2d"], to_call=0), sliders(bluff=1)
    ) == pytest.approx(0.3)
    assert bluff_chance(
        make_view(["7h", "2d"], to_call=20), sliders(bluff=1)
    ) == pytest.approx(0.15)


def test_bluffs_when_checked_to():
    view = make_view(["7h", "2d"], to_call=0)
    action, _, reason = decide(view, sliders(bluff=1), FixedRoll(0.2))
    assert action == "raise"
    assert "bluffing" in reason


def test_no_bluff_when_roll_misses():
    view = make_view(["7h", "2d"], to_call=0)
    assert decide(view, sliders(bluff=1), FixedRoll(0.5))[0] == "check"


def test_bluffs_less_facing_a_bet():
    view = make_view(["7h", "2d"], to_call=20)
    assert decide(view, sliders(bluff=1), FixedRoll(0.2))[0] == "fold"


def test_zero_bluff_never_bluffs():
    view = make_view(["7h", "2d"], to_call=0)
    assert decide(view, sliders(bluff=0), FixedRoll(0.0))[0] == "check"
