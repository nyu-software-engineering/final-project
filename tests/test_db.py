"""Verify MongoDB connection settings without opening a database connection."""

from unittest import TestCase
from unittest.mock import MagicMock, patch

from pymongo import ASCENDING, DESCENDING

from backend import db


class SettingsTests(TestCase):
    """Read configuration from the environment with local defaults."""

    def test_defaults_when_unset(self):
        """Fall back to the local docker compose database."""
        self.assertEqual(db.settings({}), (db.DEFAULT_URI, db.DEFAULT_DB_NAME))

    def test_blank_values_use_defaults(self):
        """Treat whitespace-only values as missing."""
        env = {"MONGO_URI": "  ", "MONGO_DB_NAME": ""}
        self.assertEqual(db.settings(env), (db.DEFAULT_URI, db.DEFAULT_DB_NAME))

    def test_reads_configured_values(self):
        """Use the configured URI and database name, trimmed."""
        env = {"MONGO_URI": " mongodb://example:27017 ", "MONGO_DB_NAME": "test_db"}
        self.assertEqual(db.settings(env), ("mongodb://example:27017", "test_db"))

    def test_reads_process_environment_by_default(self):
        """Use os.environ when no mapping is passed."""
        env = {"MONGO_URI": "mongodb://env:27017", "MONGO_DB_NAME": "env_db"}
        with patch.dict("os.environ", env, clear=True):
            self.assertEqual(db.settings(), ("mongodb://env:27017", "env_db"))


class ConnectTests(TestCase):
    """Build the client with the options the repository depends on."""

    def test_connect_configures_client(self):
        """Request timezone-aware datetimes, majority writes and a short timeout."""
        factory = MagicMock()
        env = {"MONGO_URI": "mongodb://example:27017", "MONGO_DB_NAME": "game"}
        client, database = db.connect(env, client_factory=factory)
        factory.assert_called_once_with(
            "mongodb://example:27017",
            tz_aware=True,
            w="majority",
            serverSelectionTimeoutMS=db.SERVER_TIMEOUT_MS,
        )
        self.assertIs(client, factory.return_value)
        client.__getitem__.assert_called_once_with("game")
        self.assertIs(database, client.__getitem__.return_value)

    def test_ping_reports_server_status(self):
        """Return True only when the server answers ok."""
        client = MagicMock()
        client.admin.command.return_value = {"ok": 1.0}
        self.assertTrue(db.ping(client))
        client.admin.command.assert_called_once_with("ping")
        client.admin.command.return_value = {}
        self.assertFalse(db.ping(client))


class IndexTests(TestCase):
    """Create the indexes the session reads and leaderboard rely on."""

    def test_sessions_collection_creates_indexes(self):
        """Index owner lookups and the leaderboard filter and sort."""
        database = MagicMock()
        collection = database.__getitem__.return_value
        result = db.sessions_collection(database)
        database.__getitem__.assert_called_with(db.SESSIONS)
        self.assertIs(result, collection)
        created = {
            call.kwargs["name"]: call.args[0]
            for call in collection.create_index.call_args_list
        }
        leaderboard = [("status", 1), ("completed_at", 1), ("user_id", 1)]
        leaderboard.append(("total_score", -1))
        self.assertEqual(
            created, {"user_id": [("user_id", 1)], "leaderboard": leaderboard}
        )

    def test_index_directions_match_pymongo(self):
        """Guard the numeric directions used above against PyMongo changes."""
        self.assertEqual((ASCENDING, DESCENDING), (1, -1))
