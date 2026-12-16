import mongomock
import pytest

from arena import worker
from arena.engine_client import EngineError
from arena.worker import POLL_SECONDS, claim_tournament, get_db, main, run_next, work


@pytest.fixture
def db():
    return mongomock.MongoClient().poker_arena


@pytest.fixture
def runs(monkeypatch):
    calls = []

    def fake_run(db, tournament):
        calls.append(db.tournaments.find_one({"_id": tournament["_id"]}))
        return []

    monkeypatch.setattr(worker, "run_tournament", fake_run)
    return calls


def fail_with(monkeypatch, error):
    def fake_run(*_args):
        raise error

    monkeypatch.setattr(worker, "run_tournament", fake_run)


def queue(db, created_at=1, status="queued"):
    doc = {
        "status": status,
        "bot_ids": [],
        "hands_per_match": 10,
        "seed": 1,
        "created_at": created_at,
    }
    return db.tournaments.insert_one(doc).inserted_id


def status_of(db, tournament_id):
    return db.tournaments.find_one({"_id": tournament_id})["status"]


def test_claim_returns_none_when_queue_is_empty(db):
    assert claim_tournament(db) is None


def test_claim_marks_running_and_sets_started_at(db):
    tournament_id = queue(db)
    claimed = claim_tournament(db)
    assert claimed["_id"] == tournament_id
    assert claimed["status"] == "running"
    assert "started_at" in claimed


def test_claim_takes_oldest_first(db):
    newer = queue(db, created_at=2)
    older = queue(db, created_at=1)
    assert claim_tournament(db)["_id"] == older
    assert claim_tournament(db)["_id"] == newer


def test_claim_skips_tournaments_that_are_not_queued(db):
    for status in ("running", "done", "failed"):
        queue(db, status=status)
    assert claim_tournament(db) is None


def test_run_next_is_idle_without_work(db, runs):
    assert run_next(db) is None
    assert not runs


def test_run_next_marks_done(db, runs):
    tournament_id = queue(db)
    assert run_next(db) == "done"
    assert runs[0]["status"] == "running"
    tournament = db.tournaments.find_one({"_id": tournament_id})
    assert tournament["status"] == "done"
    assert tournament["error"] is None
    assert "finished_at" in tournament


@pytest.mark.usefixtures("runs")
def test_tournament_is_only_claimed_once(db):
    queue(db)
    assert run_next(db) == "done"
    assert run_next(db) is None


def test_failure_marks_failed_with_error(db, monkeypatch):
    fail_with(
        monkeypatch, EngineError("game engine returned 400: hands must be 1-10000")
    )
    tournament_id = queue(db)
    assert run_next(db) == "failed"
    tournament = db.tournaments.find_one({"_id": tournament_id})
    assert tournament["status"] == "failed"
    assert tournament["error"] == "game engine returned 400: hands must be 1-10000"
    assert "finished_at" in tournament


def test_error_without_message_uses_its_type(db, monkeypatch):
    fail_with(monkeypatch, KeyError())
    tournament_id = queue(db)
    run_next(db)
    assert db.tournaments.find_one({"_id": tournament_id})["error"] == "KeyError"


@pytest.mark.usefixtures("runs")
def test_work_sleeps_only_when_idle(db):
    tournament_id = queue(db)
    sleeps = []
    work(db, sleep=sleeps.append, rounds=3)
    assert sleeps == [POLL_SECONDS, POLL_SECONDS]
    assert status_of(db, tournament_id) == "done"


def test_get_db_uses_environment(monkeypatch):
    monkeypatch.setattr(worker, "MongoClient", mongomock.MongoClient)
    monkeypatch.setenv("MONGO_DBNAME", "arena_test")
    assert get_db().name == "arena_test"


def test_main_runs_the_worker_on_the_database(db, monkeypatch):
    seen = []
    monkeypatch.setattr(worker, "get_db", lambda: db)
    monkeypatch.setattr(worker, "work", seen.append)
    main()
    assert seen[0] is db
