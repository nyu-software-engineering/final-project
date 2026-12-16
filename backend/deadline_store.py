"""Persist the engine's first deadline for each turn in MongoDB."""

from datetime import datetime, timezone

from pymongo import ReadPreference, ReturnDocument
from pymongo.errors import DuplicateKeyError

from backend.game_engine import DeadlineStore
from backend.game_sessions import validate_id

TURN_DEADLINES = "turn_deadlines"


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Expected a timezone-aware deadline")
    return value.astimezone(timezone.utc)


class MongoDeadlineStore(DeadlineStore):
    """Use the collection's unique _id index to serialize competing opens."""

    def __init__(self, collection):
        if not collection.write_concern.acknowledged:
            raise ValueError("Deadline storage requires acknowledged writes")
        self._collection = collection.with_options(
            read_preference=ReadPreference.PRIMARY,
            codec_options=collection.codec_options.with_options(
                tz_aware=True, tzinfo=timezone.utc
            ),
        )

    def get(self, turn_id: str) -> datetime | None:
        """Read the stored deadline without opening a missing turn."""
        validate_id(turn_id)
        document = self._collection.find_one({"_id": turn_id})
        return None if document is None else self._deadline(document)

    def get_or_create(self, turn_id: str, proposed: datetime) -> datetime:
        """Return the winning deadline at BSON precision, even on retries."""
        validate_id(turn_id)
        try:
            document = self._collection.find_one_and_update(
                {"_id": turn_id},
                {"$setOnInsert": {"deadline": _utc(proposed)}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
        except DuplicateKeyError:
            # Another worker may have inserted the same turn during the upsert.
            winner = self.get(turn_id)
            if winner is None:
                raise
            return winner
        return self._deadline(document)

    @staticmethod
    def _deadline(document: dict | None) -> datetime:
        if document is None or "deadline" not in document:
            raise RuntimeError("Missing stored deadline")
        try:
            return _utc(document["deadline"])
        except ValueError as error:
            raise RuntimeError("Invalid stored deadline") from error
