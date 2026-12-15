"""Persist one game per document in an injected MongoDB collection."""

from dataclasses import asdict
from datetime import datetime, timezone

from .game_sessions import SessionState, Turn, validate_id


class SessionConflict(ValueError):
    """The game is missing, completed, or already contains this turn."""


def _utc(value: datetime) -> datetime:
    """PyMongo returns naive UTC by default, or aware times when configured."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _active(session_id: str) -> dict:
    validate_id(session_id)
    return {"_id": session_id, "status": "active", "completed_at": None}


def _completed_games(owner_id: str) -> dict:
    validate_id(owner_id)
    return {"user_id": owner_id, "status": "completed", "completed_at": {"$ne": None}}


class SessionRepository:
    """Use acknowledged writes and conditional updates without upserts."""

    def __init__(self, collection):
        self._collection = collection

    def save_new(self, state: SessionState) -> None:
        """Insert an empty game. MongoDB enforces uniqueness on _id."""
        validate_id(state.session_id)
        validate_id(state.user_id)
        if state.turns or state.completed_at is not None:
            raise ValueError("Expected a new session")
        self._collection.insert_one(
            {
                "_id": state.session_id,
                "user_id": state.user_id,
                "started_at": state.started_at,
                "completed_at": None,
                "status": state.status,
                "turns": [],
                "total_score": 0,
                "completed_turns": 0,
            }
        )

    def get_session(
        self, session_id: str, *, owner_id: str | None = None
    ) -> SessionState | None:
        """Load an immutable snapshot, deriving totals from the turn history."""
        validate_id(session_id)
        query = {"_id": session_id}
        if owner_id is not None:
            validate_id(owner_id)
            query["user_id"] = owner_id
        document = self._collection.find_one(query)
        if document is None:
            return None
        end = document["completed_at"]
        return SessionState(
            session_id=document["_id"],
            user_id=document["user_id"],
            started_at=_utc(document["started_at"]),
            turns=tuple(Turn(**turn) for turn in document["turns"]),
            completed_at=_utc(end) if end is not None else None,
        )

    def history(self, owner_id: str) -> list[dict]:
        """Return completed games newest first, breaking timestamp ties by ID."""
        games = self._collection.find(
            _completed_games(owner_id),
            {"_id": 1, "total_score": 1, "completed_at": 1},
            sort=[("completed_at", -1), ("_id", 1)],
        )
        return [
            {
                "session_id": game["_id"],
                "total_score": game["total_score"],
                "completed_at": _utc(game["completed_at"]).isoformat(),
            }
            for game in games
        ]

    def stats(self, owner_id: str) -> dict:
        """Summarize final scores in one pass over the player's games."""
        games = self._collection.find(
            _completed_games(owner_id), {"_id": 0, "total_score": 1}
        )
        count = total = highest = 0
        for game in games:
            score = game["total_score"]
            if count == 0 or score > highest:
                highest = score
            count += 1
            total += score

        return {
            "total_games_played": count,
            "highest_score": highest,
            "average_score": total / count if count else 0,
            "total_points_earned": total,
        }

    def leaderboard(self) -> list[dict]:
        """Rank each player's best completed score, sharing ranks on ties."""
        games = self._collection.find(
            {"status": "completed", "completed_at": {"$ne": None}},
            {"_id": 0, "user_id": 1, "total_score": 1},
        )
        best = {}
        for game in games:
            player = game["user_id"]
            score = game["total_score"]
            if player not in best or score > best[player]:
                best[player] = score

        rankings = []
        rank = 0
        for player in sorted(best, key=lambda user: (-best[user], user)):
            score = best[player]
            if not rankings or score != rankings[-1]["score"]:
                rank = len(rankings) + 1
            rankings.append({"rank": rank, "user_id": player, "score": score})
        return rankings

    def record_points(self, session_id: str, turn: Turn) -> None:
        """Append one engine award and increment both counters atomically."""
        condition = _active(session_id)
        condition["turns.turn_id"] = {"$ne": turn.turn_id}
        self._update(
            condition,
            {
                "$push": {"turns": asdict(turn)},
                "$inc": {"total_score": turn.points, "completed_turns": 1},
            },
        )

    def complete_session(self, session_id: str) -> None:
        """Finalize the stored game once using the database server's clock."""
        self._update(
            _active(session_id),
            {"$set": {"status": "completed"}, "$currentDate": {"completed_at": True}},
        )

    def _update(self, condition, changes):
        result = self._collection.update_one(condition, changes, upsert=False)
        if result.matched_count == 0:
            raise SessionConflict(
                "Session missing, completed, or turn already recorded"
            )
