from engine.stats import add_hand, new_stats, rates


def act(bot, action, street="preflop", amount=0):
    return {
        "street": street,
        "bot_id": bot,
        "action": action,
        "amount": amount,
        "reason": "",
    }


FOLDED_PREFLOP = {
    "actions": [
        act("a", "small_blind", amount=10),
        act("b", "big_blind", amount=20),
        act("a", "fold"),
    ],
    "winners": [{"bot_id": "b", "amount": 30, "hand": None}],
}
SHOWDOWN = {
    "actions": [
        act("a", "small_blind", amount=10),
        act("b", "big_blind", amount=20),
        act("a", "raise", amount=50),
        act("b", "call", amount=40),
        act("a", "bet", "flop", 60),
        act("b", "call", "flop", 60),
    ],
    "winners": [{"bot_id": "a", "amount": 240, "hand": "pair"}],
}
SPLIT = {
    "actions": [
        act("a", "small_blind", amount=10),
        act("b", "big_blind", amount=20),
        act("a", "call", amount=10),
        act("b", "check"),
    ],
    "winners": [
        {"bot_id": "a", "amount": 20, "hand": "flush"},
        {"bot_id": "b", "amount": 20, "hand": "flush"},
    ],
}


def test_starts_at_zero():
    assert all(value == 0 for value in new_stats(["a", "b"])["a"].values())


def test_win_without_showdown():
    stats = add_hand(new_stats(["a", "b"]), FOLDED_PREFLOP)
    assert stats["b"]["hands_won"] == 1
    assert stats["b"]["showdowns_won"] == 0
    assert stats["b"]["biggest_pot"] == 30
    assert stats["a"]["hands_won"] == 0


def test_showdown_win_and_biggest_pot():
    stats = new_stats(["a", "b"])
    for history in (FOLDED_PREFLOP, SHOWDOWN, FOLDED_PREFLOP):
        add_hand(stats, history)
    assert stats["a"]["showdowns_won"] == 1
    assert stats["a"]["biggest_pot"] == 240
    assert stats["b"]["hands_won"] == 2
    assert stats["b"]["biggest_pot"] == 30


def test_split_pot_counts_for_both():
    stats = add_hand(new_stats(["a", "b"]), SPLIT)
    assert stats["a"]["hands_won"] == stats["b"]["hands_won"] == 1
    assert stats["a"]["biggest_pot"] == 40


def test_blinds_are_not_voluntary():
    stats = add_hand(new_stats(["a", "b"]), FOLDED_PREFLOP)
    assert stats["a"]["vpip"] == stats["b"]["vpip"] == 0


def test_vpip_and_preflop_raise():
    stats = new_stats(["a", "b"])
    add_hand(stats, SHOWDOWN)
    add_hand(stats, SPLIT)
    assert stats["a"]["vpip"] == 2
    assert stats["a"]["pfr"] == 1
    assert stats["b"]["vpip"] == 1
    assert stats["b"]["pfr"] == 0


def test_postflop_bets_are_not_preflop_raises():
    history = {
        "actions": [
            act("a", "small_blind", amount=10),
            act("b", "big_blind", amount=20),
            act("a", "call", amount=10),
            act("b", "check"),
            act("b", "bet", "flop", 20),
            act("a", "fold", "flop"),
        ],
        "winners": [{"bot_id": "b", "amount": 60, "hand": None}],
    }
    stats = add_hand(new_stats(["a", "b"]), history)
    assert stats["b"]["vpip"] == 0
    assert stats["b"]["pfr"] == 0


def test_rates_turn_counts_into_fractions():
    stats = new_stats(["a", "b"])
    for history in (SHOWDOWN, SPLIT, FOLDED_PREFLOP):
        add_hand(stats, history)
    summary = rates(stats, 3)
    assert summary["a"]["vpip"] == 0.667
    assert summary["a"]["pfr"] == 0.333
    assert summary["a"]["hands_won"] == 2
    assert stats["a"]["vpip"] == 2
