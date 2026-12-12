import random

from engine.decision import continue_line, hand_strength, raise_line, raise_size
from engine.validate import SLIDER_KEYS

ROYAL_BOARD = ["Ah", "Kh", "Qh", "Jh", "Th"]


def sliders(**changes):
    return dict({key: 0.5 for key in SLIDER_KEYS}, **changes)


def make_view(hole, board=(), street="preflop", to_call=20, pot=30, can_raise=True,
              min_raise_to=40, max_raise_to=1000, players_in=3):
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
        "num_players": 3,
        "seats_after_button": 0,
        "actions": [],
    }


def test_preflop_strength_used_before_flop():
    assert hand_strength(make_view(["As", "Ah"]), random.Random(1), 10) == 1.0


def test_equity_used_after_flop():
    view = make_view(["2c", "3d"], ROYAL_BOARD, street="river", players_in=2)
    assert hand_strength(view, random.Random(1), 10) == 0.5


def test_tighter_bots_need_stronger_hands():
    view = make_view(["9h", "8h"])
    assert continue_line(view, sliders(tightness=1)) > continue_line(view, sliders(tightness=0))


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