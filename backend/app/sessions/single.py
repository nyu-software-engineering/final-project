"""Singleplayer sessions: start a game, get the current matchup, and vote.

Sessions are stored in the ``sessions`` collection with ``mode: "single"``::

    {
        "session_id": "a1b2c3d4e5f6a7b8",
        "mode": "single",
        "genre_ids": [35, 27],
        "account_id": "..." | None,
        "state": {...},               # the matchup algorithm's game state
        "created_at": datetime,
        "completed_at": datetime | None,
    }
"""
# need to est mode for every singleplayer session
MODE = "single"

# bad request handling
class SessionError(Exception):
    """A session request that can't be done; ``status`` is the HTTP code."""

    status = 400


class SessionNotFound(SessionError):
    """No session has that id."""

    status = 404


class SessionConflict(SessionError):
    """The request doesn't fit the session's current state."""

    status = 409
