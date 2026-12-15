"""Player progress aggregation from completed game sessions."""

from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import PyMongoError

from data.validation import validate_user_id

from .errors import DataStoreError
from .users import require_user_exists


def _empty_progress() -> dict:
    """Return initial statistics for a player without completed games."""
    return {
        "games_played": 0,
        "total_bananas": 0,
        "total_xp": 0,
        "personal_best": None,
    }


def get_player_progress(db: Database, user_id: ObjectId) -> dict:
    """Calculate player statistics from completed game sessions."""
    validate_user_id(user_id)
    require_user_exists(db, user_id)

    pipeline = [
        {
            "$match": {
                "user_id": user_id,
                "status": "completed",
            }
        },
        {
            "$group": {
                "_id": None,
                "games_played": {"$sum": 1},
                "total_bananas": {"$sum": "$result.bananas_collected"},
                "total_xp": {"$sum": "$result.xp_awarded"},
                "personal_best": {"$max": "$result.score"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "games_played": 1,
                "total_bananas": 1,
                "total_xp": 1,
                "personal_best": 1,
            }
        },
    ]

    try:
        progress = next(db.runs.aggregate(pipeline), None)
        if progress is None:
            return _empty_progress()

        return progress

    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve player progress.") from error
