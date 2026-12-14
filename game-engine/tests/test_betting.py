import pytest

from engine.betting import BettingRound


def new_round(order=("a", "b", "c"), bets=None):
    stacks = {player: 1000 for player in order}
    for player, amount in (bets or {}).items():
        stacks[player] -= amount
    return BettingRound(order, stacks, big_blind=20, bets=bets), stacks


def preflop():
    return new_round(order=("c", "a", "b"), bets={"a": 10, "b": 20})


def test_everyone_checks():
    rnd, _ = new_round()
    for player in ("a", "b", "c"):
        assert rnd.next_player() == player
        assert rnd.act(player, "check") == ("check", 0)
    assert rnd.next_player() is None


def test_big_blind_gets_option():
    rnd, stacks = preflop()
    assert rnd.act("c", "call") == ("call", 20)
    assert rnd.act("a", "call") == ("call", 10)
    assert rnd.next_player() == "b"
    assert rnd.act("b", "check") == ("check", 0)
    assert rnd.next_player() is None
    assert stacks == {"a": 980, "b": 980, "c": 980}


def test_round_ends_when_one_player_left():
    rnd, _ = preflop()
    rnd.act("c", "fold")
    rnd.act("a", "fold")
    assert rnd.next_player() is None
    assert rnd.remaining() == ["b"]


def test_short_stack_call_goes_all_in():
    rnd, stacks = preflop()
    stacks["c"] = 15
    assert rnd.act("c", "call") == ("call", 15)
    assert stacks["c"] == 0


def test_wrong_player_cannot_act():
    rnd, _ = new_round()
    with pytest.raises(ValueError, match="turn"):
        rnd.act("b", "check")


def test_cannot_check_facing_bet():
    rnd, _ = preflop()
    with pytest.raises(ValueError, match="cannot check"):
        rnd.act("c", "check")


def test_cannot_call_nothing():
    rnd, _ = new_round()
    with pytest.raises(ValueError, match="nothing to call"):
        rnd.act("a", "call")


def test_unknown_action():
    rnd, _ = new_round()
    with pytest.raises(ValueError, match="unknown action"):
        rnd.act("a", "shove")


def test_bet_then_raise_reopens_action():
    rnd, _ = new_round()
    assert rnd.act("a", "raise", 50) == ("bet", 50)
    assert rnd.act("b", "raise", 150) == ("raise", 150)
    assert rnd.act("c", "call") == ("call", 150)
    assert rnd.next_player() == "a"
    assert rnd.act("a", "call") == ("call", 100)
    assert rnd.next_player() is None


def test_raise_below_minimum_rejected():
    rnd, _ = new_round()
    rnd.act("a", "raise", 50)
    with pytest.raises(ValueError, match="minimum raise is to 100"):
        rnd.act("b", "raise", 80)


def test_raise_must_beat_current_bet():
    rnd, _ = preflop()
    with pytest.raises(ValueError, match="above the current bet"):
        rnd.act("c", "raise", 20)


def test_raise_capped_at_stack_is_all_in():
    rnd, stacks = new_round()
    assert rnd.act("a", "raise", 5000) == ("bet", 1000)
    assert stacks["a"] == 0
    rnd.act("b", "call")
    rnd.act("c", "fold")
    assert rnd.next_player() is None


def test_short_all_in_raise_allowed():
    rnd, stacks = new_round()
    stacks["b"] = 70
    rnd.act("a", "raise", 50)
    assert rnd.act("b", "raise", 70) == ("raise", 70)
    assert rnd.min_raise == 50


def test_options_facing_bet():
    rnd, _ = new_round()
    rnd.act("a", "raise", 50)
    assert rnd.options("b") == {
        "to_call": 50,
        "can_check": False,
        "can_raise": True,
        "min_raise_to": 100,
        "max_raise_to": 1000,
    }


def test_options_unopened():
    rnd, _ = new_round()
    opts = rnd.options("a")
    assert opts["can_check"]
    assert opts["min_raise_to"] == 20


def test_cannot_raise_when_everyone_else_all_in():
    rnd, _ = new_round(order=("a", "b"))
    rnd.act("a", "raise", 1000)
    opts = rnd.options("b")
    assert opts["to_call"] == 1000
    assert not opts["can_raise"]
    assert opts["max_raise_to"] == 0


def test_short_stack_cannot_raise():
    rnd, stacks = new_round()
    stacks["b"] = 40
    rnd.act("a", "raise", 50)
    opts = rnd.options("b")
    assert opts["to_call"] == 40
    assert not opts["can_raise"]
