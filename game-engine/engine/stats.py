VOLUNTARY = {"call", "bet", "raise"}
RAISES = {"bet", "raise"}


def new_stats(players):
    return {
        player: {
            "hands_won": 0,
            "showdowns_won": 0,
            "biggest_pot": 0,
            "vpip": 0,
            "pfr": 0,
        }
        for player in players
    }


def add_hand(stats, history):
    for player, line in stats.items():
        preflop = {
            action["action"]
            for action in history["actions"]
            if action["bot_id"] == player and action["street"] == "preflop"
        }
        line["vpip"] += bool(preflop & VOLUNTARY)
        line["pfr"] += bool(preflop & RAISES)
    pot = sum(winner["amount"] for winner in history["winners"])
    for winner in history["winners"]:
        line = stats[winner["bot_id"]]
        line["hands_won"] += 1
        line["showdowns_won"] += winner["hand"] is not None
        line["biggest_pot"] = max(line["biggest_pot"], pot)
    return stats


def rates(stats, hands):
    return {
        player: dict(
            line, vpip=round(line["vpip"] / hands, 3), pfr=round(line["pfr"] / hands, 3)
        )
        for player, line in stats.items()
    }
