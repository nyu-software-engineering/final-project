import json
from datetime import datetime
from pathlib import Path

import mongomock
import pytest
from bson import ObjectId
from flask import Flask
from jinja2 import DictLoader

from results import bp
from results.demo_data import demo_hand

EXAMPLE_HAND = (
    Path(__file__).resolve().parents[3] / "docs" / "examples" / "hand-history.json"
)


@pytest.fixture
def db():
    return mongomock.MongoClient()["poker_arena"]


@pytest.fixture
def client(db):
    app = Flask(__name__)
    app.config.update(TESTING=True, DB=db)
    app.jinja_loader = DictLoader(
        {
            "base.html": "{% block title %}{% endblock %}{% block content %}{% endblock %}"
        }
    )
    app.register_blueprint(bp)
    return app.test_client()


@pytest.fixture
def example_hand():
    return json.loads(EXAMPLE_HAND.read_text())


@pytest.fixture
def league(db):
    """Three bots and three matches, small enough to check every number by hand."""
    ids = [ObjectId() for _ in range(3)]
    db.bots.insert_many(
        [
            {"_id": i, "name": n, "owner": "tester"}
            for i, n in zip(ids, ["Ace", "Bluff", "Chip"])
        ]
    )
    a, b, c = map(str, ids)
    tournament = str(ObjectId())

    def add_match(minute, results, tournament_id=tournament):
        return db.matches.insert_one(
            {
                "tournament_id": tournament_id,
                "bot_ids": [r[0] for r in results],
                "seed": minute,
                "hands_played": 100,
                "created_at": datetime(2026, 12, 1, 12, minute),
                "results": [
                    {"bot_id": i, "net_chips": chips, "hands_won": won}
                    for i, chips, won in results
                ],
            }
        ).inserted_id

    m1 = add_match(0, [(a, 500, 60), (b, -500, 40)])
    m2 = add_match(5, [(a, -200, 45), (c, 200, 55)])
    m3 = add_match(10, [(b, 0, 50), (c, 0, 50)], "other-tournament")
    db.ratings.insert_many(
        [{"_id": a, "elo": 1216.4}, {"_id": b, "elo": 1190}, {"_id": c, "elo": 1201}]
    )

    folded = {
        "match_id": str(m1),
        "hand_no": 1,
        "button": a,
        "hole_cards": {a: ["2c", "7d"], b: ["As", "Ah"]},
        "board": [],
        "actions": [
            {
                "street": "preflop",
                "bot_id": a,
                "action": "small_blind",
                "amount": 10,
                "reason": "",
            },
            {
                "street": "preflop",
                "bot_id": b,
                "action": "big_blind",
                "amount": 20,
                "reason": "",
            },
            {
                "street": "preflop",
                "bot_id": a,
                "action": "fold",
                "amount": 0,
                "reason": "weak hand",
            },
        ],
        "winners": [{"bot_id": b, "amount": 30, "hand": None}],
    }
    showdown = demo_hand(m1, 2, a, b)  # match_id left as an ObjectId on purpose
    db.hands.insert_many([folded, showdown])
    return {
        "a": a,
        "b": b,
        "c": c,
        "m1": str(m1),
        "m2": str(m2),
        "m3": str(m3),
        "tournament": tournament,
    }
