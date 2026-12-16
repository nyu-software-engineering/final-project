from itertools import combinations


def check_bot_ids(bot_ids):
    """Raise ValueError unless there are at least two bots and no repeats."""
    if len(bot_ids) < 2:
        raise ValueError("a tournament needs at least 2 bots")
    if len(set(bot_ids)) != len(bot_ids):
        raise ValueError("bot_ids must be unique")


def schedule(bot_ids, seed):
    """Return one match per pair of bots, with match seed = tournament seed + pair index."""
    check_bot_ids(bot_ids)
    return [
        {"bot_ids": list(pair), "seed": seed + index}
        for index, pair in enumerate(combinations(bot_ids, 2))
    ]
