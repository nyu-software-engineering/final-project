import random
from datetime import datetime, timezone

from bson import ObjectId

MIN_BOTS = 2
MAX_BOTS = 16
MIN_HANDS = 10
MAX_HANDS = 1000
DEFAULT_HANDS = 200


class TournamentError(ValueError):
    pass


def parse_hands(raw):
    try:
        hands = int(raw)
    except (TypeError, ValueError) as error:
        raise TournamentError("hands per match must be a whole number") from error
    if not MIN_HANDS <= hands <= MAX_HANDS:
        raise TournamentError(f"hands per match must be {MIN_HANDS}-{MAX_HANDS}")
    return hands


def create_tournament(db, bot_ids, hands_per_match=DEFAULT_HANDS, seed=None, created_by=None):
    unique = list(dict.fromkeys(bot_ids))
    if not MIN_BOTS <= len(unique) <= MAX_BOTS:
        raise TournamentError(f"pick {MIN_BOTS}-{MAX_BOTS} different bots")
    if not all(ObjectId.is_valid(bot_id) for bot_id in unique):
        raise TournamentError("unknown bot")
    object_ids = [ObjectId(bot_id) for bot_id in unique]
    if db.bots.count_documents({"_id": {"$in": object_ids}}) != len(unique):
        raise TournamentError("unknown bot")
    doc = {
        "status": "queued",
        "bot_ids": unique,
        "hands_per_match": parse_hands(hands_per_match),
        "seed": random.randrange(2**31) if seed is None else seed,
        "created_by": created_by,
        "created_at": datetime.now(timezone.utc),
    }
    return str(db.tournaments.insert_one(doc).inserted_id)


def recent_tournaments(db, limit=20):
    return list(db.tournaments.find().sort("_id", -1).limit(limit))
