"""MongoDB index initialization for Monkey Mayhem."""

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .errors import DataStoreError


def ensure_indexes(db: Database) -> None:
    """Create the indexes required by the application."""
    try:
        db.users.create_index(
            [("username_normalized", ASCENDING)],
            unique=True,
            name="unique_username",
        )

        db.users.create_index(
            [("email_normalized", ASCENDING)],
            unique=True,
            name="unique_email",
        )

        db.runs.create_index(
            [
                ("user_id", ASCENDING),
                ("status", ASCENDING),
                ("completed_at", DESCENDING),
            ],
            name="user_completed_runs",
        )

    except PyMongoError as error:
        raise DataStoreError("Failed to initialize MongoDB indexes.") from error
