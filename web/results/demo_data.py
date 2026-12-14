"""
Fills a database with made up bots, matches and hands so the results pages can be tried out before
the arena has played real tournaments
"""

import os
import random
from datetime import datetime, timedelta, timezone
from itertools import combinations

from pymongo import MongoClient

BOT_NAMES = [
    "Calling Station",
    "The Rock",
    "Maniac",
    "Card Shark",
    "Nit",
    "Bluff Master",
    "Grinder",
    "Wildcard",
]
SLIDER_KEYS = [
    "tightness",
    "aggression",
    "bluff",
    "bet_size",
    "stubbornness",
    "tilt",
    "position",
    "adapt",
]


def update_elo(rating_a, rating_b, score_a, k=32):
    change = k * (score_a - 1 / (1 + 10 ** ((rating_b - rating_a) / 400)))
    return rating_a + change, rating_b - change


def demo_hand(match_id, hand_no, bot_a, bot_b):
    """The hand from docs/examples/hand-history.json, played heads-up."""
    button, other = (bot_a, bot_b) if hand_no % 2 else (bot_b, bot_a)
    steps = [
        ("preflop", button, "small_blind", 10, ""),
        ("preflop", other, "big_blind", 20, ""),
        ("preflop", button, "raise", 50, "strong hand on the button"),
        ("preflop", other, "call", 40, "pocket pair, good price"),
        ("flop", other, "check", 0, "slow playing a set"),
        ("flop", button, "bet", 80, "top pair, top kicker"),
        ("flop", other, "call", 80, "slow playing a set"),
        ("turn", other, "check", 0, "low aggression"),
        ("turn", button, "check", 0, "pot control"),
        ("river", other, "check", 0, "low aggression"),
        ("river", button, "bet", 150, "value bet top pair"),
        ("river", other, "call", 150, "equity 0.95"),
    ]
    return {
        "match_id": match_id,
        "hand_no": hand_no,
        "button": button,
        "hole_cards": {button: ["Ah", "Kd"], other: ["7s", "7h"]},
        "board": ["Ks", "7d", "2c", "9h", "3s"],
        "actions": [
            dict(zip(("street", "bot_id", "action", "amount", "reason"), step))
            for step in steps
        ],
        "winners": [{"bot_id": other, "amount": 580, "hand": "three of a kind"}],
    }


def seed(db, n_bots=6, hands_per_match=200, saved_hands=3, random_seed=7):
    rng = random.Random(random_seed)
    for name in ("bots", "tournaments", "matches", "hands", "ratings"):
        db[name].delete_many({})

    start = datetime.now(timezone.utc) - timedelta(days=1)
    bot_ids = [
        str(
            db.bots.insert_one(
                {
                    "name": name,
                    "owner": "demo",
                    "sliders": {key: round(rng.random(), 2) for key in SLIDER_KEYS},
                    "created_at": start,
                }
            ).inserted_id
        )
        for name in BOT_NAMES[:n_bots]
    ]
    tournament_id = str(
        db.tournaments.insert_one(
            {
                "status": "done",
                "bot_ids": bot_ids,
                "hands_per_match": hands_per_match,
                "seed": random_seed,
                "created_at": start,
            }
        ).inserted_id
    )

    elo = dict.fromkeys(bot_ids, 1200.0)
    played = dict.fromkeys(bot_ids, 0)
    pairs = list(combinations(bot_ids, 2))
    for index, (a, b) in enumerate(pairs):
        net = rng.randint(-60, 60) * 25
        won = rng.randint(hands_per_match // 3, 2 * hands_per_match // 3)
        match_id = str(
            db.matches.insert_one(
                {
                    "tournament_id": tournament_id,
                    "bot_ids": [a, b],
                    "seed": random_seed + index,
                    "hands_played": hands_per_match,
                    "results": [
                        {"bot_id": a, "net_chips": net, "hands_won": won},
                        {
                            "bot_id": b,
                            "net_chips": -net,
                            "hands_won": hands_per_match - won,
                        },
                    ],
                    "created_at": start + timedelta(minutes=index),
                }
            ).inserted_id
        )
        if saved_hands:
            db.hands.insert_many(
                [demo_hand(match_id, n, a, b) for n in range(1, saved_hands + 1)]
            )

        elo[a], elo[b] = update_elo(
            elo[a], elo[b], 1.0 if net > 0 else 0.0 if net < 0 else 0.5
        )
        played[a] += 1
        played[b] += 1

    for bot_id in bot_ids:
        db.ratings.insert_one(
            {
                "_id": bot_id,
                "elo": round(elo[bot_id], 1),
                "matches_played": played[bot_id],
                "updated_at": start,
            }
        )
    return {
        "bots": len(bot_ids),
        "matches": len(pairs),
        "hands": len(pairs) * saved_hands,
    }


def main():
    client = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))
    summary = seed(client[os.environ.get("MONGO_DBNAME", "poker_arena")])
    print(
        f"Seeded {summary['bots']} bots, {summary['matches']} matches and {summary['hands']} hands"
    )


if __name__ == "__main__":  # pragma: no cover
    main()
