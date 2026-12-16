import mongomock
import pytest
from bson import ObjectId

from app import create_app
from tournaments.store import (
    DEFAULT_HANDS,
    MAX_BOTS,
    TournamentError,
    create_tournament,
    parse_hands,
    recent_tournaments,
)


@pytest.fixture
def db():
    return mongomock.MongoClient()["poker_arena"]


@pytest.fixture
def client(db):
    return create_app(db).test_client()


@pytest.fixture
def bot_ids(db):
    result = db.bots.insert_many([{"name": f"bot{n}", "owner": "veer"} for n in range(3)])
    return [str(bot_id) for bot_id in result.inserted_ids]


def log_in(client, username="veer"):
    with client.session_transaction() as session:
        session["user"] = username


def test_create_tournament_queues_job(db, bot_ids):
    create_tournament(db, bot_ids, 50, seed=7, created_by="veer")
    saved = db.tournaments.find_one()
    assert saved["status"] == "queued"
    assert saved["bot_ids"] == bot_ids
    assert saved["hands_per_match"] == 50
    assert saved["seed"] == 7
    assert saved["created_by"] == "veer"
    assert "created_at" in saved


def test_create_tournament_defaults(db, bot_ids):
    create_tournament(db, bot_ids)
    saved = db.tournaments.find_one()
    assert saved["hands_per_match"] == DEFAULT_HANDS
    assert isinstance(saved["seed"], int)


def test_duplicate_bots_count_once(db, bot_ids):
    create_tournament(db, [bot_ids[0], bot_ids[1], bot_ids[0]])
    assert db.tournaments.find_one()["bot_ids"] == bot_ids[:2]


def test_needs_two_different_bots(db, bot_ids):
    with pytest.raises(TournamentError):
        create_tournament(db, bot_ids[:1])
    with pytest.raises(TournamentError):
        create_tournament(db, [bot_ids[0], bot_ids[0]])


def test_too_many_bots(db):
    result = db.bots.insert_many([{"name": str(n)} for n in range(MAX_BOTS + 1)])
    with pytest.raises(TournamentError):
        create_tournament(db, [str(bot_id) for bot_id in result.inserted_ids])


def test_unknown_bots_are_rejected(db, bot_ids):
    with pytest.raises(TournamentError, match="unknown bot"):
        create_tournament(db, [bot_ids[0], "not-an-id"])
    with pytest.raises(TournamentError, match="unknown bot"):
        create_tournament(db, [bot_ids[0], str(ObjectId())])
    assert db.tournaments.count_documents({}) == 0


@pytest.mark.parametrize("raw, expected", [("200", 200), (10, 10), ("1000", 1000)])
def test_parse_hands(raw, expected):
    assert parse_hands(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", None, "2.5", "9", "1001"])
def test_parse_hands_rejects_bad_values(raw):
    with pytest.raises(TournamentError):
        parse_hands(raw)


def test_recent_tournaments_newest_first(db, bot_ids):
    first = create_tournament(db, bot_ids, seed=1)
    second = create_tournament(db, bot_ids, seed=2)
    assert [str(t["_id"]) for t in recent_tournaments(db)] == [second, first]


def test_new_requires_login(client):
    response = client.get("/tournaments/new")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_new_lists_bots(client, bot_ids):
    log_in(client)
    page = client.get("/tournaments/new")
    assert page.status_code == 200
    assert b"bot0" in page.data
    assert b"Rock" in page.data


def test_start_tournament(client, db, bot_ids):
    log_in(client)
    response = client.post("/tournaments/new", data={"bot_ids": bot_ids[:2], "hands_per_match": "50"})
    assert response.status_code == 302
    saved = db.tournaments.find_one()
    assert saved["bot_ids"] == bot_ids[:2]
    assert saved["hands_per_match"] == 50
    assert saved["created_by"] == "veer"


def test_start_tournament_shows_errors(client, db, bot_ids):
    log_in(client)
    page = client.post("/tournaments/new", data={"bot_ids": bot_ids[:1], "hands_per_match": "50"})
    assert page.status_code == 200
    assert b"pick 2-16 different bots" in page.data
    assert db.tournaments.count_documents({}) == 0


def test_list_tournaments(client, db, bot_ids):
    done = create_tournament(db, bot_ids[:2], seed=1)
    db.tournaments.update_one({"_id": ObjectId(done)}, {"$set": {"status": "done"}})
    failed = create_tournament(db, bot_ids[1:], seed=2)
    db.tournaments.update_one(
        {"_id": ObjectId(failed)}, {"$set": {"status": "failed", "error": "engine down"}}
    )
    create_tournament(db, [bot_ids[0], bot_ids[2]], seed=3)
    db.bots.delete_one({"_id": ObjectId(bot_ids[2])})
    page = client.get("/tournaments")
    assert page.status_code == 200
    for text in [b"queued", b"done", b"engine down", b"deleted bot", f"tournament={done}".encode()]:
        assert text in page.data
    assert f"tournament={failed}".encode() not in page.data


def test_list_tournaments_empty(client):
    assert b"No tournaments yet." in client.get("/tournaments").data
