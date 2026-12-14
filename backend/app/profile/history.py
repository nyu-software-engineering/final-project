"""Track which movies each account has watched or been shown.

Records live in the ``history`` collection, one per account per movie::

    {"account_id": ObjectId, "movie_id": <tmdb_id>, "status": "watched" | "seen",
     "updated_at": datetime}

"watched" means the user said they watched it; "seen" means it appeared in
one of their sessions. Marking a movie watched upgrades a "seen" record.
"""

from datetime import UTC, datetime

from bson import ObjectId
from bson.errors import InvalidId

from app.db import get_db

WATCHED = "watched"
SEEN = "seen"


def _account_oid(account_id):
    """Accept an account id as a string or ObjectId and return an ObjectId."""
    if isinstance(account_id, ObjectId):
        return account_id
    try:
        return ObjectId(account_id)
    except (InvalidId, TypeError) as error:
        raise ValueError(f"Invalid account id: {account_id!r}") from error


def mark_watched(account_id, tmdb_id):
    """Record that the account watched a movie."""
    get_db().history.update_one(
        {"account_id": _account_oid(account_id), "movie_id": int(tmdb_id)},
        {"$set": {"status": WATCHED, "updated_at": datetime.now(UTC)}},
        upsert=True,
    )


def unmark_watched(account_id, tmdb_id):
    """Remove a watched movie. Returns False if it wasn't marked watched."""
    result = get_db().history.delete_one(
        {
            "account_id": _account_oid(account_id),
            "movie_id": int(tmdb_id),
            "status": WATCHED,
        }
    )
    return result.deleted_count == 1


def mark_seen(account_id, tmdb_ids):
    """Record that movies were shown to the account in a session.

    Movies already marked watched stay watched.
    """
    account = _account_oid(account_id)
    now = datetime.now(UTC)
    for tmdb_id in tmdb_ids:
        get_db().history.update_one(
            {"account_id": account, "movie_id": int(tmdb_id)},
            {"$setOnInsert": {"status": SEEN, "updated_at": now}},
            upsert=True,
        )


def watched_ids(account_id):
    """Return the account's watched movie ids, most recently watched first."""
    records = (
        get_db()
        .history.find({"account_id": _account_oid(account_id), "status": WATCHED})
        .sort("updated_at", -1)
    )
    return [record["movie_id"] for record in records]


def get_excluded_ids(account_id, include_seen=False):
    """Return movie ids that shouldn't appear in the account's next session.

    Pass the result as ``exclude_ids`` to ``app.movies.get_movie_pool``.
    Watched movies are always excluded; ``include_seen`` also excludes movies
    the account was already shown. Guests (``account_id`` None) exclude nothing.
    """
    if account_id is None:
        return []
    statuses = [WATCHED, SEEN] if include_seen else [WATCHED]
    records = get_db().history.find(
        {"account_id": _account_oid(account_id), "status": {"$in": statuses}},
        {"movie_id": 1},
    )
    return [record["movie_id"] for record in records]
