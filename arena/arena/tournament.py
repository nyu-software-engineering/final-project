from datetime import datetime, timezone

from bson import ObjectId

from arena.elo import START_RATING, update_ratings
from arena.engine_client import play, play_request
from arena.schedule import schedule

HISTORY_SAMPLE = 20


def now():
    return datetime.now(timezone.utc)


def as_object_id(bot_id):
    return ObjectId(bot_id) if ObjectId.is_valid(bot_id) else bot_id


def load_bots(db, bot_ids):
    query = {"_id": {"$in": [as_object_id(bot_id) for bot_id in bot_ids]}}
    bots = {str(doc["_id"]): doc for doc in db.bots.find(query)}
    missing = [bot_id for bot_id in bot_ids if bot_id not in bots]
    if missing:
        raise ValueError(f"unknown bots: {', '.join(missing)}")
    return bots


def get_rating(db, bot_id):
    doc = db.ratings.find_one({"_id": bot_id})
    return doc["elo"] if doc else START_RATING


def save_rating(db, bot_id, elo):
    db.ratings.update_one(
        {"_id": bot_id},
        {"$set": {"elo": elo, "updated_at": now()}, "$inc": {"matches_played": 1}},
        upsert=True,
    )


def update_match_ratings(db, bot_ids, results):
    first, second = bot_ids
    chips = {result["bot_id"]: result["net_chips"] for result in results}
    new_first, new_second = update_ratings(
        get_rating(db, first), get_rating(db, second), chips[first]
    )
    save_rating(db, first, new_first)
    save_rating(db, second, new_second)


def save_match(db, tournament_id, bot_ids, response):
    doc = {
        "tournament_id": tournament_id,
        "bot_ids": bot_ids,
        "seed": response["seed"],
        "hands_played": response["hands_played"],
        "results": response["results"],
        "created_at": now(),
    }
    match_id = str(db.matches.insert_one(doc).inserted_id)
    histories = response.get("histories", [])
    if histories:
        db.hands.insert_many(
            [dict(history, match_id=match_id) for history in histories]
        )
    return match_id


def play_match(db, tournament_id, bots, match, hands, engine_url=None):
    players = [bots[bot_id] for bot_id in match["bot_ids"]]
    body = play_request(players, hands, match["seed"], min(HISTORY_SAMPLE, hands))
    response = play(body, url=engine_url)
    match_id = save_match(db, tournament_id, match["bot_ids"], response)
    update_match_ratings(db, match["bot_ids"], response["results"])
    return match_id


def run_tournament(db, tournament, engine_url=None):
    bot_ids = [str(bot_id) for bot_id in tournament["bot_ids"]]
    matches = schedule(bot_ids, tournament["seed"])
    bots = load_bots(db, bot_ids)
    hands = tournament["hands_per_match"]
    return [
        play_match(db, str(tournament["_id"]), bots, match, hands, engine_url)
        for match in matches
    ]
