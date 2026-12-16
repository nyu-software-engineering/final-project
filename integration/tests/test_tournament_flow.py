from datetime import datetime, timezone

import mongomock
import pytest
from bson import ObjectId
from flask import Flask
from jinja2 import DictLoader

from app import create_app
from arena import engine_client
from arena.tournament import HISTORY_SAMPLE
from arena.worker import run_next
from engine.presets import PRESETS
from results import bp, queries

HANDS = 30
BASE_TEMPLATE = "{% block title %}{% endblock %}{% block content %}{% endblock %}"


class EngineResponse:
    def __init__(self, response):
        self.status_code = response.status_code
        self.text = response.get_data(as_text=True)
        self.reason = response.status
        self.body = response.get_json(silent=True)

    def json(self):
        if self.body is None:
            raise ValueError("no json")
        return self.body


@pytest.fixture
def db():
    return mongomock.MongoClient().poker_arena


@pytest.fixture(autouse=True)
def engine(monkeypatch):
    client = create_app().test_client()

    def post(url, json, timeout):
        assert url.endswith("/play") and timeout > 0
        return EngineResponse(client.post("/play", json=json))

    monkeypatch.setattr(engine_client.requests, "post", post)


@pytest.fixture
def web(db):
    app = Flask("web")
    app.config.update(TESTING=True, DB=db)
    app.jinja_loader = DictLoader({"base.html": BASE_TEMPLATE})
    app.register_blueprint(bp)
    return app.test_client()


def add_bots(db, count):
    ids = []
    for preset in PRESETS[:count]:
        doc = {
            "name": preset["name"],
            "owner": "tester",
            "sliders": dict(preset["sliders"]),
        }
        ids.append(str(db.bots.insert_one(doc).inserted_id))
    return ids


def play_tournament(db, bot_ids, hands=HANDS, seed=7):
    doc = {
        "status": "queued",
        "bot_ids": bot_ids,
        "hands_per_match": hands,
        "seed": seed,
        "created_at": datetime.now(timezone.utc),
    }
    tournament_id = db.tournaments.insert_one(doc).inserted_id
    run_next(db)
    return db.tournaments.find_one({"_id": tournament_id})


def match_results(db, tournament):
    matches = db.matches.find({"tournament_id": str(tournament["_id"])}).sort("seed", 1)
    return [match["results"] for match in matches]


def test_queued_tournament_is_played_through_the_real_engine(db):
    tournament = play_tournament(db, add_bots(db, 3))
    assert tournament["status"] == "done"
    assert tournament["error"] is None
    matches = list(db.matches.find({"tournament_id": str(tournament["_id"])}))
    assert len(matches) == 3
    for match in matches:
        assert match["hands_played"] == HANDS
        assert sum(result["net_chips"] for result in match["results"]) == 0


def test_hand_histories_are_saved_for_every_match(db):
    play_tournament(db, add_bots(db, 3))
    for match in db.matches.find():
        hands = list(db.hands.find({"match_id": str(match["_id"])}).sort("hand_no", 1))
        assert [hand["hand_no"] for hand in hands] == list(
            range(1, min(HISTORY_SAMPLE, HANDS) + 1)
        )
        assert all(len(cards) == 2 for cards in hands[0]["hole_cards"].values())


def test_ratings_follow_match_results(db):
    bot_ids = add_bots(db, 3)
    play_tournament(db, bot_ids)
    ratings = {doc["_id"]: doc for doc in db.ratings.find()}
    assert set(ratings) == set(bot_ids)
    assert all(rating["matches_played"] == 2 for rating in ratings.values())
    assert sum(rating["elo"] for rating in ratings.values()) == pytest.approx(1200 * 3)


def test_two_bot_winner_moves_by_half_k(db):
    bot_ids = add_bots(db, 2)
    first, second = bot_ids[0], bot_ids[1]
    play_tournament(db, bot_ids)
    chips = {
        result["bot_id"]: result["net_chips"]
        for result in db.matches.find_one()["results"]
    }
    sign = (chips[first] > 0) - (chips[first] < 0)
    elo = {doc["_id"]: doc["elo"] for doc in db.ratings.find()}
    assert elo[first] == pytest.approx(1200 + 16 * sign)
    assert elo[second] == pytest.approx(1200 - 16 * sign)


def test_same_seed_replays_the_same_matches(db):
    bot_ids = add_bots(db, 3)
    first = play_tournament(db, bot_ids)
    second = play_tournament(db, bot_ids)
    assert match_results(db, first) == match_results(db, second)


def test_engine_rejection_marks_tournament_failed(db):
    tournament = play_tournament(db, add_bots(db, 2), hands=0)
    assert tournament["status"] == "failed"
    assert tournament["error"].startswith("game engine returned 400: hands must be")


def test_bad_sliders_are_reported_by_the_engine(db):
    bot_ids = add_bots(db, 2)
    db.bots.update_one({"_id": ObjectId(bot_ids[0])}, {"$unset": {"sliders.bluff": ""}})
    tournament = play_tournament(db, bot_ids)
    assert tournament["status"] == "failed"
    assert "missing sliders: bluff" in tournament["error"]
    assert db.matches.count_documents({}) == 0


def test_unknown_bot_fails_the_tournament(db):
    tournament = play_tournament(db, [*add_bots(db, 1), str(ObjectId())])
    assert tournament["status"] == "failed"
    assert tournament["error"].startswith("unknown bots:")


def test_leaderboard_reads_arena_ratings(db, web):
    bot_ids = add_bots(db, 3)
    play_tournament(db, bot_ids)
    rows = {row["bot_id"]: row for row in queries.leaderboard(db)}
    for bot_id in bot_ids:
        assert rows[bot_id]["matches"] == 2
        assert rows[bot_id]["elo"] == round(db.ratings.find_one({"_id": bot_id})["elo"])
    page = web.get("/leaderboard")
    assert page.status_code == 200
    assert all(preset["name"] in page.get_data(as_text=True) for preset in PRESETS[:3])


def test_match_and_replay_pages_show_arena_matches(db, web):
    play_tournament(db, add_bots(db, 2))
    match_id = str(db.matches.find_one()["_id"])
    assert web.get(f"/matches/{match_id}").status_code == 200
    assert web.get(f"/matches/{match_id}/hands/1").status_code == 200
