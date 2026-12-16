"""Store player accounts with immutable public handles and Argon2id hashes."""

import re
from secrets import token_bytes

from pymongo.errors import DuplicateKeyError

from .db import SESSIONS

try:
    from argon2 import PasswordHasher, Type
    from argon2.exceptions import VerificationError
except ModuleNotFoundError:
    ARGON_AVAILABLE = False
    VerificationError = ValueError
else:
    ARGON_AVAILABLE = True


def password_hasher():
    """Do not start account services without the declared Argon2 dependency."""
    if not ARGON_AVAILABLE:
        raise RuntimeError("Install backend requirements to enable Argon2id")
    return PasswordHasher(type=Type.ID)


def credentials(payload):
    """Reject extra fields and cap password input without truncating it."""
    if not isinstance(payload, dict) or payload.keys() != {"username", "password"}:
        return None
    name, password = payload["username"], payload["password"]
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_]{3,24}", name):
        return None
    if not isinstance(password, str) or not 15 <= len(password) <= 128:
        return None
    try:
        password.encode("utf-8")
    except UnicodeError:
        return None
    return name.lower(), password


class Accounts:
    """MongoDB's unique _id is the public, normalized leaderboard handle."""

    def __init__(self, database):
        self.users = database["users"]
        self.games = database[SESSIONS]
        self.hasher = password_hasher()
        self._dummy = self.hasher.hash(token_bytes(32))

    def register(self, name, password):
        """Hash before insertion so duplicate names follow the same costly path."""
        encoded = self.hasher.hash(password)
        if self.games.find_one({"user_id": name}, {"_id": 1}) is not None:
            return False
        try:
            self.users.insert_one({"_id": name, "password_hash": encoded})
        except DuplicateKeyError:
            return False
        return True

    def verify(self, name, password):
        """Use the same verification work for missing accounts."""
        user = self.users.find_one({"_id": name})
        encoded = user["password_hash"] if user else self._dummy
        try:
            self.hasher.verify(encoded, password)
        except (VerificationError, ValueError):
            return False
        if not user:
            return False
        if self.hasher.check_needs_rehash(encoded):
            self.users.update_one(
                {"_id": name, "password_hash": encoded},
                {"$set": {"password_hash": self.hasher.hash(password)}},
            )
        return True
