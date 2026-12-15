"""Leaderboard aggregation from completed game sessions."""

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .errors import DataStoreError
from .validation import validate_leaderboard_limit

DEFAULT_LEADERBOARD_LIMIT = 20


def get_leaderboard(
    db: Database,
    limit: int = DEFAULT_LEADERBOARD_LIMIT,
) -> list[dict]:
    """Return ranked players based on their highest completed game score."""
    validate_leaderboard_limit(limit)

    pipeline = [
        {
            "$match": {
                "status": "completed",
            }
        },
        {
            "$group": {
                "_id": "$user_id",
                "personal_best": {"$max": "$result.score"},
            }
        },
        {
            "$lookup": {
                "from": "users",
                "localField": "_id",
                "foreignField": "_id",
                "as": "player",
            }
        },
        {
            "$unwind": "$player",
        },
        {
            "$sort": {
                "personal_best": DESCENDING,
                "player.username_normalized": ASCENDING,
                "_id": ASCENDING,
            }
        },
        {
            "$limit": limit,
        },
        {
            "$project": {
                "_id": 0,
                "username": "$player.username",
                "personal_best": 1,
            }
        },
    ]

    try:
        return list(db.runs.aggregate(pipeline))
    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve leaderboard.") from error
