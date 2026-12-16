"""Persistent login sessions, distinct from gameplay records."""

import hmac
import secrets
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument

IDLE = timedelta(minutes=30)
ABSOLUTE = timedelta(hours=8)


def now_utc():
    """Use UTC for both MongoDB comparisons and absolute limits."""
    return datetime.now(timezone.utc)


class AuthSessions:
    """Store keyed digests only. TTL deletion is housekeeping, not authorization."""

    def __init__(self, database, key):
        self.records = database["auth_sessions"]
        self.key = key
        self.records.create_index("expires_at", expireAfterSeconds=0)

    def digest(self, purpose, value):
        """Separate cookie lookup, CSRF and rate-limit keys."""
        return hmac.digest(self.key, f"{purpose}:{value}".encode(), "sha256").hex()

    def issue(self, player=None):
        """Create a new opaque identifier for anonymous or authenticated use."""
        token = secrets.token_urlsafe(32)
        now = now_utc()
        self.records.insert_one(
            {
                "_id": self.digest("session", token),
                "user_id": player,
                "created_at": now,
                "last_seen_at": now,
                "expires_at": now + IDLE,
            }
        )
        return token

    def lookup(self, token):
        """Exclude expired sessions even before MongoDB's TTL monitor runs."""
        now = now_utc()
        return self.records.find_one(
            {
                "_id": self.digest("session", token),
                "expires_at": {"$gt": now},
                "created_at": {"$gt": now - ABSOLUTE},
            }
        )

    def touch(self, record):
        """Do not resurrect expired or revoked sessions on concurrent requests."""
        now = now_utc()
        until = min(now + IDLE, record["created_at"] + ABSOLUTE)
        result = self.records.update_one(
            {
                "_id": record["_id"],
                "expires_at": {"$gt": now},
                "created_at": {"$gt": now - ABSOLUTE},
            },
            {"$max": {"last_seen_at": now, "expires_at": until}},
        )
        return result.matched_count == 1

    def revoke(self, record):
        """Consume a pre-login session or invalidate an authenticated session."""
        return self.records.delete_one({"_id": record["_id"]}).deleted_count == 1

    def within_limit(self, scope, value, limit):
        """Shared fixed-window counters expire automatically alongside sessions."""
        now = now_utc()
        bucket = int(now.timestamp()) // 300
        key = self.digest("rate", f"{scope}:{bucket}:{value}")
        record = self.records.find_one_and_update(
            {"_id": "rate:" + key},
            {
                "$inc": {"attempts": 1},
                "$setOnInsert": {"expires_at": now + timedelta(minutes=6)},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return record["attempts"] <= limit
