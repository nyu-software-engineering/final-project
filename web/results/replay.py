"""Turns a stored hand history into the step by step frames the replay viewer shows"""

SUITS = {"s": "\u2660", "h": "\u2665", "d": "\u2666", "c": "\u2663"}
STREETS = ["preflop", "flop", "turn", "river"]
BOARD_SIZE = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}
DEFAULT_STACK = 1000
NEEDS_ARTICLE = {"pair", "straight", "flush", "full house", "straight flush"}
ACTION_TEXT = {
    "small_blind": "{name} posts the small blind ({amount})",
    "big_blind": "{name} posts the big blind ({amount})",
    "fold": "{name} folds",
    "check": "{name} checks",
    "call": "{name} calls {amount}",
    "bet": "{name} bets {amount}",
    "raise": "{name} raises to {total}",
}


def short_id(bot_id):
    return "bot-" + str(bot_id)[-6:]


def card_view(card):
    if not isinstance(card, str) or len(card) != 2 or card[1] not in SUITS:
        return {"code": str(card), "rank": "?", "suit": "", "red": False}
    rank = "10" if card[0] == "T" else card[0]
    return {"code": card, "rank": rank, "suit": SUITS[card[1]], "red": card[1] in "hd"}


def seat_order(hand):
    seats = list(hand.get("hole_cards", {}))
    others = [hand.get("button")] + [
        x.get("bot_id") for x in hand.get("actions", []) + hand.get("winners", [])
    ]
    for bot_id in others:
        if bot_id and bot_id not in seats:
            seats.append(bot_id)
    return seats


def describe_action(name, action, total):
    kind = action.get("action", "")
    template = ACTION_TEXT.get(kind, "{name} {kind} {amount}")
    return template.format(
        name=name, kind=kind, amount=action.get("amount", 0), total=total
    )


def describe_winners(winners, names):
    if not winners:
        return "Hand over"
    text = ", ".join(
        f"{names.get(w['bot_id']) or short_id(w['bot_id'])} wins {w.get('amount', 0)}"
        for w in winners
    )
    if len(winners) > 1:
        text = "Split pot: " + text
    category = winners[0].get("hand")
    if not category:
        return text + " after everyone else folded"
    return f"{text} with {'a ' if category in NEEDS_ARTICLE else ''}{category}"


def build_replay(hand, names=None, starting_stack=DEFAULT_STACK):
    seats = seat_order(hand)
    names = {b: (names or {}).get(b) or short_id(b) for b in seats}
    board = hand.get("board", [])
    hole_cards = hand.get("hole_cards", {})
    stacks = dict.fromkeys(seats, starting_stack)
    bets = dict.fromkeys(seats, 0)
    state = {
        "street": "preflop",
        "shown": 0,
        "pot": 0,
        "folded": set(),
        "winners": set(),
    }
    frames = []

    def snapshot(text, kind, actor=None, reason=""):
        frames.append(
            {
                "street": state["street"],
                "kind": kind,
                "text": text,
                "reason": reason or "",
                "actor": actor,
                "pot": state["pot"],
                "board": [card_view(c) for c in board[: state["shown"]]],
                "seats": [
                    {
                        "bot_id": b,
                        "name": names[b],
                        "stack": stacks[b],
                        "bet": bets[b],
                        "folded": b in state["folded"],
                        "button": b == hand.get("button"),
                        "winner": b in state["winners"],
                        "cards": [card_view(c) for c in hole_cards.get(b, [])],
                    }
                    for b in seats
                ],
            }
        )

    def advance(street):
        if street not in STREETS:
            return
        while STREETS.index(state["street"]) < STREETS.index(street):
            state["street"] = STREETS[STREETS.index(state["street"]) + 1]
            bets.update(dict.fromkeys(seats, 0))
            dealt = state["shown"]
            state["shown"] = min(BOARD_SIZE[state["street"]], len(board))
            new_cards = " ".join(
                c["rank"] + c["suit"]
                for c in map(card_view, board[dealt : state["shown"]])
            )
            label = state["street"].capitalize()
            snapshot(f"{label}: {new_cards}" if new_cards else label, "street")

    snapshot("Hole cards are dealt", "deal")
    for action in hand.get("actions", []):
        bot_id = action.get("bot_id")
        if bot_id not in stacks:
            continue
        advance(action.get("street", state["street"]))
        amount = action.get("amount") or 0
        stacks[bot_id] -= amount
        bets[bot_id] += amount
        state["pot"] += amount
        if action.get("action") == "fold":
            state["folded"].add(bot_id)
        snapshot(
            describe_action(names[bot_id], action, bets[bot_id]),
            "action",
            bot_id,
            action.get("reason"),
        )

    # deal any streets nobody acted on, e.g. after an all-in
    advance([s for s in STREETS if BOARD_SIZE[s] <= len(board)][-1])

    winners = hand.get("winners", [])
    for w in winners:
        stacks[w["bot_id"]] += w.get("amount", 0)
    state["pot"] = max(state["pot"] - sum(w.get("amount", 0) for w in winners), 0)
    state["winners"] = {w["bot_id"] for w in winners}
    bets.update(dict.fromkeys(seats, 0))
    snapshot(describe_winners(winners, names), "result")
    return frames
