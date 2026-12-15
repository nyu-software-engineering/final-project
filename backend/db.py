"""Open the MongoDB connection and collections that the backend writes to."""

import os
from collections.abc import Mapping

from pymongo import ASCENDING, DESCENDING, MongoClient

DEFAULT_URI = "mongodb://localhost:27017"
DEFAULT_DB_NAME = "cs_krillion"
SESSIONS = "sessions"
SERVER_TIMEOUT_MS = 5000


def settings(environ: Mapping[str, str] | None = None) -> tuple[str, str]:
    """Read the connection string and database name, falling back to local dev."""
    env = os.environ if environ is None else environ
    uri = env.get("MONGO_URI", "").strip() or DEFAULT_URI
    name = env.get("MONGO_DB_NAME", "").strip() or DEFAULT_DB_NAME
    return uri, name


def connect(environ: Mapping[str, str] | None = None, client_factory=MongoClient):
    """Create one client per process with acknowledged, majority writes.

    Return the client so the host app can close it, and the selected database.
    """
    uri, name = settings(environ)
    client = client_factory(
        uri,
        tz_aware=True,
        w="majority",
        serverSelectionTimeoutMS=SERVER_TIMEOUT_MS,
    )
    return client, client[name]


def ping(client) -> bool:
    """Report whether the server answers, for startup and health checks."""
    return client.admin.command("ping").get("ok") == 1


def ensure_indexes(database) -> None:
    """Create the session indexes. MongoDB skips indexes that already exist."""
    sessions = database[SESSIONS]
    sessions.create_index([("user_id", ASCENDING)], name="user_id")
    sessions.create_index(
        [
            ("status", ASCENDING),
            ("completed_at", ASCENDING),
            ("user_id", ASCENDING),
            ("total_score", DESCENDING),
        ],
        name="leaderboard",
    )


def sessions_collection(database):
    """Prepare the sessions collection to pass into SessionRepository."""
    ensure_indexes(database)
    return database[SESSIONS]
