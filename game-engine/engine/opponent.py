from collections import Counter

MIN_ACTIONS = 10
NORMAL_FOLD_RATE = 0.4
NORMAL_AGGRESSION = 0.3


def record_hand(stats, history):
    for action in history["actions"]:
        stats.setdefault(action["bot_id"], Counter())[action["action"]] += 1
    return stats


def tendencies(counts):
    facing_bet = counts["fold"] + counts["call"] + counts["raise"]
    voluntary = facing_bet + counts["check"] + counts["bet"]
    if voluntary < MIN_ACTIONS:
        return None
    return {
        "fold_rate": counts["fold"] / max(facing_bet, 1),
        "aggression": (counts["bet"] + counts["raise"]) / voluntary,
    }


def table_read(stats, me):
    reads = [tendencies(counts) for bot, counts in stats.items() if bot != me]
    reads = [read for read in reads if read]
    if not reads:
        return None
    return {
        key: sum(read[key] for read in reads) / len(reads)
        for key in ("fold_rate", "aggression")
    }


def _clamp(value):
    return min(max(value, 0.0), 1.0)


def adapted_sliders(sliders, stats, me):
    read = table_read(stats, me)
    if read is None or not sliders["adapt"]:
        return sliders
    weight = sliders["adapt"]
    adjusted = dict(sliders)
    adjusted["bluff"] = _clamp(
        sliders["bluff"] + weight * (read["fold_rate"] - NORMAL_FOLD_RATE)
    )
    adjusted["tightness"] = _clamp(
        sliders["tightness"] - weight * (read["aggression"] - NORMAL_AGGRESSION)
    )
    return adjusted
