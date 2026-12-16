import mongomock
import pytest
from bson import ObjectId

from arena import tournament
from arena.engine_client import EngineError
from arena.tournament import HISTORY_SAMPLE, load_bots, run_tournament


@pytest.fixture
def db():
    return mongomock.MongoClient().poker_arena


@pytest.fixture
def engine(monkeypatch):
    state = {"calls": [], "chips": 100}

    def play(body, url=None):
        state["calls"].append({"body": body, "url": url})
        first, second = (bot["id"] for bot in body["bots"])
        return {
            "seed": body["seed"],
            "hands_played": body["hands"],
            "results": [
                {"bot_id": first, "net_chips": state["chips"]},
                {"bot_id": second, "net_chips": -state["chips"]},
            ],
            "histories": [
                {"hand_no": n, "button": first}
                for n in range(1, body["history_sample"] + 1)
            ],
        }

    monkeypatch.setattr(tournament, "play", play)
    return state


def add_bots(db, count):
    return [
        str(
            db.bots.insert_one(
                {"name": f"bot{n}", "owner": "me", "sliders": {"bluff": n / 10}}
            ).inserted_id
        )
        for n in range(count)
    ]


def make_job(bot_ids, hands=100, seed=10):
    return {
        "_id": ObjectId(),
        "status": "running",
        "bot_ids": bot_ids,
        "hands_per_match": hands,
        "seed": seed,
    }


def test_plays_one_match_per_pair(db, engine):
    job = make_job(add_bots(db, 3))
    match_ids = run_tournament(db, job)
    assert len(match_ids) == 3
    assert len(engine["calls"]) == 3
    assert db.matches.count_documents({"tournament_id": str(job["_id"])}) == 3


def test_match_seeds_follow_schedule(db, engine):
    run_tournament(db, make_job(add_bots(db, 3), seed=10))
    assert [call["body"]["seed"] for call in engine["calls"]] == [10, 11, 12]
    assert sorted(match["seed"] for match in db.matches.find()) == [10, 11, 12]


def test_sends_bot_sliders_and_hands(db, engine):
    bot_ids = add_bots(db, 2)
    run_tournament(db, make_job(bot_ids, hands=250), engine_url="http://engine:5001")
    call = engine["calls"][0]
    assert call["url"] == "http://engine:5001"
    assert call["body"]["hands"] == 250
    assert call["body"]["bots"] == [
        {"id": bot_ids[0], "sliders": {"bluff": 0.0}},
        {"id": bot_ids[1], "sliders": {"bluff": 0.1}},
    ]


@pytest.mark.usefixtures("engine")
def test_saves_match_results(db):
    bot_ids = add_bots(db, 2)
    match_id = run_tournament(db, make_job(bot_ids))[0]
    match = db.matches.find_one({"_id": ObjectId(match_id)})
    assert match["bot_ids"] == bot_ids
    assert match["hands_played"] == 100
    assert match["results"][0] == {"bot_id": bot_ids[0], "net_chips": 100}
    assert "created_at" in match


def test_saves_histories_as_hands(db, engine):
    match_id = run_tournament(db, make_job(add_bots(db, 2)))[0]
    hands = list(db.hands.find({"match_id": match_id}).sort("hand_no", 1))
    assert len(hands) == HISTORY_SAMPLE
    assert hands[0]["hand_no"] == 1
    assert engine["calls"][0]["body"]["history_sample"] == HISTORY_SAMPLE


def test_history_sample_never_exceeds_hands(db, engine):
    run_tournament(db, make_job(add_bots(db, 2), hands=5))
    assert engine["calls"][0]["body"]["history_sample"] == 5
    assert db.hands.count_documents({}) == 5


@pytest.mark.usefixtures("engine")
def test_new_bots_start_at_1200_and_winner_gains(db):
    winner, loser = add_bots(db, 2)
    run_tournament(db, make_job([winner, loser]))
    assert db.ratings.find_one({"_id": winner})["elo"] == pytest.approx(1216)
    assert db.ratings.find_one({"_id": loser})["elo"] == pytest.approx(1184)
    assert db.ratings.find_one({"_id": winner})["matches_played"] == 1


@pytest.mark.usefixtures("engine")
def test_ratings_build_on_existing_elo(db):
    first, second = add_bots(db, 2)
    db.ratings.insert_one({"_id": first, "elo": 1400.0, "matches_played": 5})
    run_tournament(db, make_job([first, second]))
    rating = db.ratings.find_one({"_id": first})
    assert 1400 < rating["elo"] < 1416
    assert rating["matches_played"] == 6


def test_draw_leaves_equal_ratings(db, engine):
    engine["chips"] = 0
    bot_ids = add_bots(db, 2)
    run_tournament(db, make_job(bot_ids))
    assert [db.ratings.find_one({"_id": bot_id})["elo"] for bot_id in bot_ids] == [
        1200,
        1200,
    ]


@pytest.mark.usefixtures("engine")
def test_every_bot_plays_every_other(db):
    bot_ids = add_bots(db, 4)
    run_tournament(db, make_job(bot_ids))
    assert all(
        db.ratings.find_one({"_id": bot_id})["matches_played"] == 3
        for bot_id in bot_ids
    )


@pytest.mark.usefixtures("engine")
def test_accepts_object_id_bot_ids(db):
    bot_ids = add_bots(db, 2)
    assert (
        len(run_tournament(db, make_job([ObjectId(bot_id) for bot_id in bot_ids]))) == 1
    )
    assert db.matches.find_one()["bot_ids"] == bot_ids


def test_unknown_bot_is_an_error(db):
    with pytest.raises(ValueError, match="unknown bots: not-an-id"):
        load_bots(db, [*add_bots(db, 1), "not-an-id"])


def test_engine_error_stops_the_tournament(db, monkeypatch):
    def broken(body, url=None):
        raise EngineError(f"game engine returned 500 for seed {body['seed']} at {url}")

    monkeypatch.setattr(tournament, "play", broken)
    with pytest.raises(EngineError, match="seed 10"):
        run_tournament(db, make_job(add_bots(db, 2)))
    assert db.matches.count_documents({}) == 0
    assert db.ratings.count_documents({}) == 0
