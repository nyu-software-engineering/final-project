"""Exercise backend authentication using generated credentials and isolated storage."""

import os
import secrets
from datetime import datetime, timedelta, timezone
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch
from uuid import uuid4

from pymongo.errors import AutoReconnect, DuplicateKeyError

from backend import db
from backend.accounts import ARGON_AVAILABLE, password_hasher
from backend.app import create_app
from backend.deadline_store import TURN_DEADLINES
from backend.game_engine.catalog import QUESTIONS


class Collection:
    """Minimal MongoDB double for the operations used by the authentication flow."""

    def __init__(self):
        self.rows = {}

    def create_index(self, *args, **kwargs):
        """Indexes are tested separately against live MongoDB."""

    def insert_one(self, document):
        """Enforce MongoDB's unique document identifier."""
        if document["_id"] in self.rows:
            raise DuplicateKeyError("duplicate")
        self.rows[document["_id"]] = document

    def find_one(self, query, _projection=None):
        """Honor expiry and owner filters."""
        if "_id" not in query:
            return next(
                (
                    record
                    for record in self.rows.values()
                    if record.get("user_id") == query["user_id"]
                ),
                None,
            )
        row = self.rows.get(query["_id"])
        if row is None:
            return None
        for key, expected in query.items():
            if key == "turns.turn_id":
                if any(turn["turn_id"] == expected["$ne"] for turn in row["turns"]):
                    return None
            elif isinstance(expected, dict):
                if not row[key] > expected["$gt"]:
                    return None
            elif row[key] != expected:
                return None
        return row.copy()

    def find(self, query, _projection, **_options):
        """Return completed games within the requested player scope."""
        return [
            row
            for row in self.rows.values()
            if row["status"] == query["status"]
            and row["completed_at"] is not None
            and row["user_id"] == query.get("user_id", row["user_id"])
        ]

    def delete_one(self, query):
        """Report whether a record was revoked."""
        return Mock(deleted_count=int(self.rows.pop(query["_id"], None) is not None))

    def find_one_and_update(self, query, updates, **_options):
        """Apply atomic counter operations to the isolated test data."""
        row = self.rows.setdefault(query["_id"], {**query, **updates["$setOnInsert"]})
        for key, amount in updates.get("$inc", {}).items():
            row[key] = row.get(key, 0) + amount
        return row.copy()

    def update_one(self, query, updates, **_options):
        """Refresh session activity or append an engine turn."""
        if not self.find_one(query):
            return Mock(matched_count=0)
        row = self.rows[query["_id"]]
        for key, value in updates.get("$max", {}).items():
            row[key] = max(row[key], value)
        row.update(updates.get("$set", {}))
        if "$currentDate" in updates:
            row["completed_at"] = datetime.now(timezone.utc)
        for key, amount in updates.get("$inc", {}).items():
            row[key] += amount
        if "$push" in updates:
            row["turns"].append(updates["$push"]["turns"])
        return Mock(matched_count=1)


ORIGIN = "https://game.example"
COOKIE = "__Host-dd_session"


class AuthTests(TestCase):
    """Use the production factory, including its real cookie and CSRF guards."""

    def setUp(self):
        settings = patch.dict(
            "os.environ",
            {"AUTH_SESSION_KEY": secrets.token_hex(32), "PUBLIC_ORIGIN": ORIGIN},
        )
        settings.start()
        self.addCleanup(settings.stop)
        if not ARGON_AVAILABLE:
            # Exercise session and HTTP behavior in isolation. The real hash
            # contract has its own explicit dependency check below.
            hasher = Mock()
            hashes = {}

            def encode(value):
                identifier = secrets.token_hex(24)
                hashes[identifier] = value
                return identifier

            def verify(identifier, value):
                if hashes[identifier] != value:
                    raise ValueError("Mismatch")
                return True

            hasher.hash.side_effect = encode
            hasher.verify.side_effect = verify
            hasher.check_needs_rehash.return_value = False
            hashing = patch("backend.accounts.password_hasher", return_value=hasher)
            hashing.start()
            self.addCleanup(hashing.stop)
        self.database = {
            name: Collection() for name in ("users", "auth_sessions", db.SESSIONS)
        }
        deadlines = Mock()
        deadlines.with_options.return_value = Collection()
        self.database[TURN_DEADLINES] = deadlines
        self.client = create_app(database=self.database).test_client()
        self.details = {
            "username": "Player_" + uuid4().hex[:8],
            "password": secrets.token_urlsafe(24),
        }

    def _status(self):
        return self.client.get("/api/auth/session", base_url=ORIGIN)

    def _post(self, path, payload, *, csrf=None, origin=ORIGIN):
        if csrf is None:
            csrf = self._status().json["csrf_token"]
        return self.client.post(
            path,
            base_url=ORIGIN,
            json=payload,
            headers={"Origin": origin, "X-CSRF-Token": csrf},
        )

    def _register(self):
        response = self._post("/api/auth/register", self.details)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json["username"] == self.details["username"].lower())
        self.assertTrue(response.cache_control.no_store)

    def _cookie(self):
        return self.client.get_cookie(COOKIE, domain="game.example").value

    def test_registration_login_logout(self):
        """Verify cookie rotation, password storage and revocation on logout."""
        before = self._status()
        cookie = self._cookie()
        self._register()
        self.assertTrue(cookie != self._cookie())
        current = self._cookie()
        self.assertTrue(current not in self.database["auth_sessions"].rows)
        flags = before.headers["Set-Cookie"]
        for flag in ("HttpOnly", "Secure", "SameSite=Lax", "Path=/"):
            self.assertTrue(flag in flags)
        account = next(iter(self.database["users"].rows.values()))

        self.assertTrue(self.details["password"] not in str(account))
        self.assertEqual(self._post("/api/auth/logout", {}).status_code, 204)
        self.client.set_cookie(COOKIE, current, domain="game.example")
        self.assertIsNone(self._status().json["username"])
        self.assertEqual(
            self._post("/api/auth/register", self.details).status_code, 401
        )
        wrong = dict(self.details, password=secrets.token_hex(20))
        self.assertEqual(self._post("/api/auth/login", wrong).status_code, 401)
        self.assertEqual(self._post("/api/auth/login", self.details).status_code, 200)

    @skipUnless(ARGON_AVAILABLE, "Requires the declared argon2-cffi package")
    def test_argon2id(self):
        """Check real password encoding, verification and randomized salts."""
        self._register()
        first = next(iter(self.database["users"].rows.values()))["password_hash"]
        self.assertTrue(first.startswith("$argon2id$"))
        self._post("/api/auth/logout", {})
        self.details["username"] = uuid4().hex[:12]
        self._register()
        second = self.database["users"].rows[self.details["username"]]["password_hash"]
        self.assertTrue(first != second)

    def test_csrf_and_identity(self):
        """Deny stale tokens, untrusted origins, forged IDs and missing headers."""
        stale = self._status().json["csrf_token"]
        for origin in ("", "https://other.example"):
            response = self._post("/api/auth/register", self.details, origin=origin)
            self.assertEqual(response.status_code, 403)
        self.assertEqual(
            self._post("/api/auth/login", self.details, csrf="").status_code, 403
        )
        self._register()
        for path in ("/api/sessions", "/api/auth/logout", "/api/sessions/x/answers"):
            self.assertEqual(self._post(path, {}, csrf=stale).status_code, 403)
        self.assertEqual(self._post("/api/auth/login", self.details).status_code, 409)
        self.assertEqual(self._post("/api/auth/logout", {}).status_code, 204)
        denied = self.client.post(
            "/api/sessions",
            base_url=ORIGIN,
            headers={"X-User-ID": self.details["username"]},
        )
        self.assertEqual(denied.status_code, 401)

    def _finish_game(self, path):
        csrf = self._status().json["csrf_token"]
        for number, question in enumerate(QUESTIONS[1:], 2):
            turn = self._post(f"{path}/rounds/{number}/open", {}, csrf=csrf).json
            payload = {"turn_id": turn["turn_id"], "answer": question.tiers[-1][0]}
            receipt = self._post(path + "/answers", payload, csrf=csrf).json
        self.assertEqual(receipt["outcome"], "won")
        self.assertEqual(receipt["total_score"], 610)
        self.assertEqual(
            self.client.get(path, base_url=ORIGIN).json["completed_turns"], 7
        )

        def results(name):
            return self.client.get("/api/sessions/" + name, base_url=ORIGIN).json

        self.assertEqual(results("stats")["highest_score"], 610)
        self.assertEqual(results("history")[0]["total_score"], 610)
        self.assertEqual(results("leaderboard")[0]["score"], 610)

    def _gameplay(self):
        self._register()
        created = self._post("/api/sessions", {})
        self.assertEqual(created.status_code, 201)
        path = created.headers["Location"]
        turn = self._post(path + "/rounds/1/open", {}).json
        payload = {"turn_id": turn["turn_id"], "answer": "Python"}
        receipt = self._post(path + "/answers", payload)
        self.assertEqual(receipt.json["points"], 10)
        self.assertEqual(self._post(path + "/answers", payload).json, receipt.json)
        self._finish_game(path)
        self._post("/api/auth/logout", {})
        self.details["username"] = uuid4().hex[:12]
        self._register()
        self.assertEqual(self.client.get(path, base_url=ORIGIN).status_code, 404)
        self.assertEqual(self._post(path + "/answers", payload).status_code, 404)
        self.assertEqual(self._post(path + "/rounds/2/open", {}).status_code, 404)

    def test_authenticated_gameplay(self):
        """Use two independently registered accounts against one game."""
        self._gameplay()

    def test_expiration(self):
        """Idle timeout and absolute timeout both work before TTL cleanup."""
        start = datetime.now(timezone.utc)
        with patch("backend.auth_sessions.now_utc") as clock:
            clock.return_value = start
            self._register()
            clock.return_value += timedelta(minutes=30)
            self.assertIsNone(self._status().json["username"])
            self.assertEqual(
                self._post("/api/auth/login", self.details).status_code, 200
            )
            for _ in range(23):
                clock.return_value += timedelta(minutes=20)
                self.assertTrue(self._status().json["username"])
            clock.return_value += timedelta(minutes=20)
            self.assertIsNone(self._status().json["username"])

    def test_validation_and_limits(self):
        """Invalid inputs are rejected before hashing. Throttling spans sessions."""
        for payload in (
            [],
            {},
            dict(self.details, password=""),
            dict(self.details, username={}),
        ):
            self.assertEqual(self._post("/api/auth/register", payload).status_code, 400)
        with patch(
            "backend.auth_sessions.AuthSessions.within_limit", return_value=False
        ):
            self.assertEqual(
                self._post("/api/auth/login", self.details).status_code, 429
            )

    def test_legacy_owner_is_reserved(self):
        """Registration cannot grant access to historical game records."""
        self.database[db.SESSIONS].insert_one(
            {"_id": uuid4().hex, "user_id": self.details["username"].lower()}
        )
        self.assertEqual(
            self._post("/api/auth/register", self.details).status_code, 401
        )
        self.assertIsNone(self._status().json["username"])

    def test_unavailable_hashing(self):
        """No alternate password implementation is used in production."""
        with patch("backend.accounts.ARGON_AVAILABLE", False):
            with self.assertRaises(RuntimeError):
                password_hasher()

    def test_invalid_unicode_and_auth_storage_errors(self):
        """Bad input and database outages do not disclose sensitive details."""
        invalid = dict(self.details, password=chr(0xD800) * 16)
        self.assertEqual(self._post("/api/auth/login", invalid).status_code, 400)
        with patch("backend.auth_sessions.AuthSessions.touch", return_value=False):
            self.assertEqual(self._status().status_code, 401)
        with patch(
            "backend.auth_sessions.AuthSessions.lookup", side_effect=AutoReconnect()
        ):
            self.assertEqual(self._status().status_code, 503)

    def test_shared_limits(self):
        """A client cannot reset the pre-login limit by dropping the cookie."""
        with patch(
            "backend.auth_sessions.now_utc", return_value=datetime.now(timezone.utc)
        ):
            for _ in range(120):
                self.client.delete_cookie(COOKIE, domain="game.example")
                self.assertEqual(self._status().status_code, 200)
            self.client.delete_cookie(COOKIE, domain="game.example")
            self.assertEqual(self._status().status_code, 429)

    def test_local_only(self):
        """Unencrypted origins require explicit development mode and loopback."""
        with patch.dict(
            "os.environ",
            {"AUTH_LOCAL_DEV": "1", "PUBLIC_ORIGIN": "http://game.example"},
        ):
            with self.assertRaises(RuntimeError):
                create_app(database=self.database)
            os.environ["PUBLIC_ORIGIN"] = "http://127.0.0.1:5050"
            local = create_app(database=self.database).test_client()
            response = local.get("/api/auth/session")
            self.assertTrue("dd_local_session=" in response.headers["Set-Cookie"])

    @skipUnless(ARGON_AVAILABLE, "Requires real password hashing")
    @skipUnless(os.getenv("RUN_AUTH_MONGO") == "1", "Local MongoDB opt-in")
    def test_live_authentication(self):
        """Exercise both authenticated owners with an isolated local database."""
        name = "auth_test_" + uuid4().hex
        pool, database = db.connect(
            {"MONGO_URI": db.DEFAULT_URI, "MONGO_DB_NAME": name}
        )
        with pool:
            database.create_collection("users")
            try:
                self.client = create_app(database=database).test_client()
                self._gameplay()
            finally:
                pool.drop_database(name)
