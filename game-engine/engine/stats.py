def new_stats(players):
    return {player: {"hands_won": 0, "showdowns_won": 0, "biggest_pot": 0} for player in players}


def add_hand(stats, history):
    pot = sum(winner["amount"] for winner in history["winners"])
    for winner in history["winners"]:
        line = stats[winner["bot_id"]]
        line["hands_won"] += 1
        line["showdowns_won"] += winner["hand"] is not None
        line["biggest_pot"] = max(line["biggest_pot"], pot)
    return stats