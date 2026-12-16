from engine.betting import BettingRound
from engine.cards import Deck
from engine.evaluator import find_winners, hand_name

STREETS = (("preflop", 0), ("flop", 3), ("turn", 1), ("river", 1))


def blind_seats(num_players, button):
    if num_players == 2:
        other = (button + 1) % 2
        return button, other, button, other
    return (
        (button + 1) % num_players,
        (button + 2) % num_players,
        (button + 3) % num_players,
        (button + 1) % num_players,
    )


def split_pot(pot, winners, players, button):
    first = (button + 1) % len(players)
    ordered = [
        player for player in players[first:] + players[:first] if player in winners
    ]
    share, odd = divmod(pot, len(ordered))
    return [
        {"bot_id": player, "amount": share + (1 if i < odd else 0)}
        for i, player in enumerate(ordered)
    ]


def _pot(stacks, starting_stack):
    return sum(starting_stack - chips for chips in stacks.values())


def play_hand(players, decide, rng, button, starting_stack, big_blind, hand_no=1):
    count = len(players)
    stacks = {player: starting_stack for player in players}
    deck = Deck(rng)
    hole_cards = {player: deck.deal(2) for player in players}
    sb, bb, preflop_first, postflop_first = blind_seats(count, button)
    small = big_blind // 2
    stacks[players[sb]] -= small
    stacks[players[bb]] -= big_blind
    actions = [
        {
            "street": "preflop",
            "bot_id": players[sb],
            "action": "small_blind",
            "amount": small,
            "reason": "",
        },
        {
            "street": "preflop",
            "bot_id": players[bb],
            "action": "big_blind",
            "amount": big_blind,
            "reason": "",
        },
    ]
    board = []
    live = list(players)

    for street, new_cards in STREETS:
        board += deck.deal(new_cards)
        first = preflop_first if street == "preflop" else postflop_first
        bets = (
            {players[sb]: small, players[bb]: big_blind}
            if street == "preflop"
            else None
        )
        order = [
            player for player in players[first:] + players[:first] if player in live
        ]
        rnd = BettingRound(order, stacks, big_blind, bets)
        while (player := rnd.next_player()) is not None:
            view = {
                "bot_id": player,
                "hole_cards": hole_cards[player],
                "board": list(board),
                "street": street,
                "pot": _pot(stacks, starting_stack),
                "options": rnd.options(player),
                "big_blind": big_blind,
                "players_in": len(rnd.remaining()),
                "num_players": count,
                "seats_after_button": (players.index(player) - button) % count,
                "actions": actions,
            }
            action, raise_to, reason = decide(view)
            name, added = rnd.act(player, action, raise_to)
            actions.append(
                {
                    "street": street,
                    "bot_id": player,
                    "action": name,
                    "amount": added,
                    "reason": reason,
                }
            )
        live = rnd.remaining()
        if len(live) == 1:
            break

    if len(live) == 1:
        winners, hand = live, None
    else:
        winners, score = find_winners(
            {player: hole_cards[player] for player in live}, board
        )
        hand = hand_name(score)
    payouts = split_pot(_pot(stacks, starting_stack), winners, players, button)
    for payout in payouts:
        payout["hand"] = hand
        stacks[payout["bot_id"]] += payout["amount"]

    history = {
        "hand_no": hand_no,
        "button": players[button],
        "hole_cards": hole_cards,
        "board": board,
        "actions": actions,
        "winners": payouts,
    }
    net = {player: stacks[player] - starting_stack for player in players}
    return history, net
