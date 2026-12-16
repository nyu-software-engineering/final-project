import logging
import os
import time

from pymongo import MongoClient, ReturnDocument

from arena.tournament import now, run_tournament

POLL_SECONDS = 5
LOGGER = logging.getLogger("arena.worker")


def get_db():
    client = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))
    return client[os.environ.get("MONGO_DBNAME", "poker_arena")]


def claim_tournament(db):
    return db.tournaments.find_one_and_update(
        {"status": "queued"},
        {"$set": {"status": "running", "started_at": now()}},
        sort=[("created_at", 1)],
        return_document=ReturnDocument.AFTER,
    )


def finish(db, tournament_id, status, error=None):
    db.tournaments.update_one(
        {"_id": tournament_id},
        {"$set": {"status": status, "finished_at": now(), "error": error}},
    )


def run_next(db):
    tournament = claim_tournament(db)
    if tournament is None:
        return None
    LOGGER.info("running tournament %s", tournament["_id"])
    try:
        run_tournament(db, tournament)
    except Exception as error:  # pylint: disable=broad-exception-caught
        finish(db, tournament["_id"], "failed", str(error) or type(error).__name__)
        LOGGER.error("tournament %s failed: %s", tournament["_id"], error)
        return "failed"
    finish(db, tournament["_id"], "done")
    LOGGER.info("tournament %s done", tournament["_id"])
    return "done"


def work(db, sleep=time.sleep, rounds=None):
    count = 0
    while rounds is None or count < rounds:
        if run_next(db) is None:
            sleep(POLL_SECONDS)
        count += 1


def main():
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    work(get_db())


if __name__ == "__main__":  # pragma: no cover
    main()
