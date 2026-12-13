from collections import Counter


def record_hand(stats, history):
    for action in history["actions"]:
        stats.setdefault(action["bot_id"], Counter())[action["action"]] += 1
    return stats