"""Game session persistence and retrieval."""

from bson import ObjectId
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .errors import DataStoreError
from .validation import validate_run_id, validate_user_id


def get_run(
    db: Database,
    run_id: ObjectId,
    user_id: ObjectId,
) -> dict | None:
    """Retrieve a game session belonging to the authenticated player."""
    validate_run_id(run_id)
    validate_user_id(user_id)

    try:
        return db.runs.find_one(
            {
                "_id": run_id,
                "user_id": user_id,
            }
        )
    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve game session.") from error
