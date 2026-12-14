import pytest

from results.replay import (
    build_replay,
    card_view,
    describe_action,
    describe_winners,
    seat_order,
)


@pytest.mark.parametrize(
    "card, rank, suit, red",
    [
        ("Ah", "A", "\u2665", True),
        ("Ts", "10", "\u2660", False),
        ("Ax", "?", "", False),
        (None, "?", "", False),
    ],
)
def test_card_view(card, rank, suit, red):
    view = card_view(card)
    assert (view["rank"], view["suit"], view["red"]) == (rank, suit, red)


@pytest.mark.parametrize(
    "kind, amount, expected",
    [
        ("small_blind", 10, "Rock posts the small blind (10)"),
        ("big_blind", 20, "Rock posts the big blind (20)"),
        ("fold", 0, "Rock folds"),
        ("check", 0, "Rock checks"),
        ("call", 40, "Rock calls 40"),
        ("bet", 80, "Rock bets 80"),
        ("raise", 50, "Rock raises to 60"),
        ("all_in", 5, "Rock all_in 5"),
    ],
)
def test_describe_action(kind, amount, expected):
    assert describe_action("Rock", {"action": kind, "amount": amount}, 60) == expected


def test_describe_winners():
    names = {"b1": "Ace", "b2": "Bluff"}
    assert describe_winners([], names) == "Hand over"
    assert describe_winners([{"bot_id": "b1", "amount": 30, "hand": None}], names) == (
        "Ace wins 30 after everyone else folded"
    )
    assert describe_winners(
        [{"bot_id": "b9", "amount": 300, "hand": "flush"}], names
    ) == ("bot-b9 wins 300 with a flush")
    split = [
        {"bot_id": "b1", "amount": 150, "hand": "two pair"},
        {"bot_id": "b2", "amount": 150, "hand": "two pair"},
    ]
    assert (
        describe_winners(split, names)
        == "Split pot: Ace wins 150, Bluff wins 150 with two pair"
    )


def test_seat_order_adds_bots_missing_from_hole_cards(example_hand):
    example_hand["winners"].append({"bot_id": "b9", "amount": 0, "hand": None})
    assert seat_order(example_hand) == ["b1", "b2", "b3", "b9"]


def test_build_replay_walks_through_the_example_hand(example_hand):
    frames = build_replay(example_hand, {"b1": "Ace", "b2": "Bluff", "b3": "Chip"})
    assert len(frames) == 18
    assert frames[0]["kind"] == "deal"
    assert [s["stack"] for s in frames[0]["seats"]] == [1000, 1000, 1000]
    assert frames[0]["seats"][0]["button"] is True

    raised = frames[3]
    assert (raised["text"], raised["reason"], raised["actor"], raised["pot"]) == (
        "Ace raises to 60",
        "strong hand on the button",
        "b1",
        90,
    )
    assert frames[4]["seats"][1]["folded"] is True

    flop = frames[6]
    assert flop["text"] == "Flop: K\u2660 7\u2666 2\u2663"
    assert len(flop["board"]) == 3
    assert all(s["bet"] == 0 for s in flop["seats"])

    last = frames[-1]
    assert last["text"] == "Chip wins 590 with three of a kind"
    assert last["pot"] == 0
    assert [s["stack"] for s in last["seats"]] == [710, 990, 1300]
    assert [s["winner"] for s in last["seats"]] == [False, False, True]


def test_build_replay_deals_the_rest_of_the_board_after_an_all_in():
    hand = {
        "hole_cards": {"x": ["As", "Ad"], "y": ["Kc", "Kd"]},
        "board": ["2s", "3s", "4s", "5d", "9c"],
        "actions": [
            {"street": "preflop", "bot_id": "x", "action": "raise", "amount": 1000},
            {"street": "preflop", "bot_id": "y", "action": "call", "amount": 1000},
        ],
        "winners": [{"bot_id": "x", "amount": 2000, "hand": "pair"}],
    }
    frames = build_replay(hand)
    assert [f["street"] for f in frames if f["kind"] == "street"] == [
        "flop",
        "turn",
        "river",
    ]
    assert frames[-1]["text"] == "bot-x wins 2000 with a pair"
    assert [s["stack"] for s in frames[-1]["seats"]] == [2000, 0]


def test_build_replay_ignores_unknown_bots_and_streets():
    hand = {
        "hole_cards": {"x": ["2c", "3d"]},
        "actions": [
            {"street": "showdown", "bot_id": "x", "action": "check"},
            {"street": "preflop", "action": "check"},
        ],
    }
    frames = build_replay(hand)
    assert [f["kind"] for f in frames] == ["deal", "action", "result"]
    assert frames[1]["street"] == "preflop"
    assert frames[-1]["text"] == "Hand over"
