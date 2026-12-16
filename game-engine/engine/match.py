import random

from engine.decision import decide
from engine.opponent import adapted_sliders, record_hand
from engine.stats import add_hand, new_stats, rates
from engine.table import play_hand
from engine.tilt import WINDOW, tilted_sliders


def play_match(
    bots, hands, seed, starting_stack=1000, big_blind=20, history_sample=0, trials=50
):
    rng = random.Random(seed)
    players = [bot["id"] for bot in bots]
    sliders = {bot["id"]: bot["sliders"] for bot in bots}
    net = dict.fromkeys(players, 0)
    recent = {player: [] for player in players}
    seen = {}
    stats = new_stats(players)
    histories = []

    def choose(view):
        player = view["bot_id"]
        tuned = tilted_sliders(sliders[player], recent[player], starting_stack)
        tuned = adapted_sliders(tuned, seen, player)
        return decide(view, tuned, rng, trials)

    for hand_no in range(1, hands + 1):
        button = (hand_no - 1) % len(players)
        history, hand_net = play_hand(
            players, choose, rng, button, starting_stack, big_blind, hand_no
        )
        for player, chips in hand_net.items():
            net[player] += chips
            recent[player] = (recent[player] + [chips])[-WINDOW:]
        record_hand(seen, history)
        add_hand(stats, history)
        if hand_no <= history_sample:
            histories.append(history)

    summary = rates(stats, hands)
    results = [
        {"bot_id": player, "net_chips": net[player], **summary[player]}
        for player in players
    ]
    return {
        "seed": seed,
        "hands_played": hands,
        "results": results,
        "histories": histories,
    }
