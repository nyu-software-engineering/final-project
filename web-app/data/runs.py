"""Game session persistence and retrieval."""

from datetime import datetime, timezone

from bson import ObjectId
from pymongo import DESCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .errors import (
    DataStoreError,
    RunConflictError,
    RunNotFoundError,
    UserNotFoundError,
)
from .validation import (
    validate_game_result,
    validate_history_limit,
    validate_required_text,
    validate_run_id,
    validate_seed,
    validate_user_id,
)


def create_run(
    db: Database,
    user_id: ObjectId,
    seed: int,
    rules_version: str,
    level_id: str,
) -> dict:
    """Create an active game session for an existing player."""
    validate_user_id(user_id)
    validate_seed(seed)
    validate_required_text(rules_version, "Rules version")
    validate_required_text(level_id, "Level ID")

    try:
        user = db.users.find_one(
            {"_id": user_id},
            {"_id": 1},
        )

        if user is None:
            raise UserNotFoundError("Player account does not exist.")

        run = {
            "_id": ObjectId(),
            "user_id": user_id,
            "seed": seed,
            "rules_version": rules_version.strip(),
            "level_id": level_id.strip(),
            "status": "active",
            "started_at": datetime.now(timezone.utc),
        }

        db.runs.insert_one(run)

        return run

    except PyMongoError as error:
        raise DataStoreError("Failed to create game session.") from error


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


def _resolve_completion_retry(
    db: Database,
    run_id: ObjectId,
    user_id: ObjectId,
    result: dict,
) -> dict:
    """Resolve repeated submissions without overwriting completed results."""
    existing = get_run(db, run_id, user_id)

    if existing is None:
        raise RunNotFoundError("Game session not found.")

    if existing["status"] == "completed" and existing.get("result") == result:
        return existing

    raise RunConflictError("Game session cannot accept these results.")


def complete_run(
    db: Database,
    run_id: ObjectId,
    user_id: ObjectId,
    result: dict,
) -> dict:
    """Atomically complete an active game session and store its results."""
    validate_run_id(run_id)
    validate_user_id(user_id)
    validate_game_result(result)

    validated_result = result.copy()

    try:
        completed = db.runs.find_one_and_update(
            {
                "_id": run_id,
                "user_id": user_id,
                "status": "active",
            },
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc),
                    "result": validated_result,
                }
            },
            return_document=ReturnDocument.AFTER,
        )
    except PyMongoError as error:
        raise DataStoreError("Failed to complete game session.") from error

    if completed is not None:
        return completed

    return _resolve_completion_retry(db, run_id, user_id, validated_result)


def get_game_history(
    db: Database,
    user_id: ObjectId,
    limit: int = 20,
) -> list[dict]:
    """Retrieve a player's most recent completed game sessions."""
    validate_user_id(user_id)
    validate_history_limit(limit)

    try:
        history = (
            db.runs.find(
                {
                    "user_id": user_id,
                    "status": "completed",
                },
                {
                    "_id": 1,
                    "level_id": 1,
                    "rules_version": 1,
                    "started_at": 1,
                    "completed_at": 1,
                    "result": 1,
                },
            )
            .sort("completed_at", DESCENDING)
            .limit(limit)
        )

        return list(history)

    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve game history.") from error
