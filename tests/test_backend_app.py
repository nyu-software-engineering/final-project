"""Verify the backend factory through both registered blueprints."""

import gc
import secrets
from unittest import TestCase
from unittest.mock import MagicMock, Mock, patch
from uuid import uuid4

from pymongo.errors import ServerSelectionTimeoutError

from backend import app as service
from backend.app import create_app
from backend.db import SESSIONS
from backend.deadline_store import TURN_DEADLINES


def mock_database():
    """Provide independent collection doubles behind a single database."""
    collections = {SESSIONS: Mock(), TURN_DEADLINES: Mock()}
    deadlines = collections[TURN_DEADLINES].with_options.return_value

    def open_turn(query, update, **_options):
        document = update["$setOnInsert"]
        deadlines.find_one.side_effect = lambda lookup: (
            document if lookup == query else None
        )
        return document

    deadlines.find_one_and_update.side_effect = open_turn
    database = MagicMock()
    database.__getitem__.side_effect = collections.__getitem__
    return database


class BackendAppTests(TestCase):
    """Exercise registration, trust boundaries and client ownership."""

    def test_no_authentication_provider(self):
        """Missing authentication stops startup before any database activity."""
        with patch.dict(
            "os.environ", {"PUBLIC_ORIGIN": "", "AUTH_SESSION_KEY": ""}
        ), patch("backend.app.db.connect") as connect:
            with self.assertRaisesRegex(RuntimeError, "current_user_id"):
                create_app()
            with self.assertRaises(RuntimeError):
                create_app(current_user_id="alice", database=mock_database())
            connect.assert_not_called()

    def test_routes_and_anonymous_access(self):
        """Check paths and verbs, then check protection on every endpoint."""
        identity = Mock(return_value=None)
        app = create_app(database=mock_database(), current_user_id=identity)
        expected = {
            ("POST", "/api/sessions"),
            ("GET", "/api/sessions/<session_id>"),
            ("GET", "/api/sessions/history"),
            ("GET", "/api/sessions/stats"),
            ("GET", "/api/sessions/leaderboard"),
            ("POST", "/api/sessions/<session_id>/rounds/<number>/open"),
            ("POST", "/api/sessions/<session_id>/answers"),
        }
        actual = [
            (method, rule.rule)
            for rule in app.url_map.iter_rules()
            for method in rule.methods - {"HEAD", "OPTIONS"}
        ]
        self.assertCountEqual(actual, expected | {("GET", "/health")})
        client = app.test_client()
        for method, path in expected:
            with self.subTest(path=path):
                url = path.replace("<session_id>", str(uuid4())).replace(
                    "<number>", "1"
                )
                response = client.open(
                    url, method=method, headers={"X-User-ID": "alice"}
                )
                self.assertEqual(response.status_code, 401)
                self.assertTrue(response.cache_control.no_store)
        self.assertEqual(identity.call_count, len(expected))

    def test_shared_session_and_identity(self):
        """Create, open, answer and read back a turn across both blueprints."""
        database = mock_database()
        sessions = database[SESSIONS]
        identity = Mock(return_value="alice")
        with patch("backend.app.db.connect") as connect:
            app = create_app(database=database, current_user_id=identity)
            connect.assert_not_called()
        client = app.test_client()
        created = client.post("/api/sessions", json={})
        self.assertEqual(created.status_code, 201)
        path = created.headers["Location"]
        document = sessions.insert_one.call_args.args[0]
        self.assertEqual(document["user_id"], "alice")
        sessions.find_one.return_value = document
        opened = client.post(f"{path}/rounds/1/open", json={})
        self.assertEqual(opened.json["kind"], "round")
        turn_id = opened.json["turn_id"]

        def save_turn(_query, update, **_options):
            document["turns"].append(update["$push"]["turns"])
            return Mock(matched_count=1)

        sessions.update_one.side_effect = save_turn
        receipt = client.post(
            f"{path}/answers", json={"turn_id": turn_id, "answer": "Python"}
        )
        self.assertEqual(receipt.json["kind"], "receipt")
        progress = client.get(path).json
        self.assertEqual(progress["completed_turns"], 1)
        self.assertEqual(progress["total_score"], receipt.json["total_score"])
        self.assertEqual(progress["turns"][0]["turn_id"], turn_id)
        self.assertEqual(identity.call_count, 4)
        identity.return_value = None
        self.assertEqual(client.get(path).status_code, 401)
        self.assertEqual(client.post(f"{path}/answers", json={}).status_code, 401)
        del client, app
        gc.collect()
        database.client.close.assert_not_called()

    def test_owned_pool_lifetime(self):
        """Reuse a configured client across requests and release it on disposal."""
        database = mock_database()
        pool = Mock()
        with patch("backend.app.db.connect", return_value=(pool, database)) as connect:
            app = create_app(current_user_id=lambda: None)
            for _ in range(2):
                app.test_client().get("/api/sessions/stats")
            connect.assert_called_once_with()
            self.assertTrue(database[SESSIONS].create_index.called)
            pool.close.assert_not_called()
        del app
        gc.collect()
        pool.close.assert_called_once_with()

    def test_startup_failure_closes_owned_client(self):
        """Index failures propagate and immediately release the connection."""
        database = mock_database()
        database[SESSIONS].create_index.side_effect = RuntimeError("index failure")
        pool = Mock()
        with patch("backend.app.db.connect", return_value=(pool, database)):
            with self.assertRaisesRegex(RuntimeError, "index failure"):
                create_app(current_user_id=lambda: None)
        pool.close.assert_called_once_with()


def fake_database():
    """Return a database mock whose sessions collection is empty."""
    database = MagicMock()
    database.__getitem__.return_value.find.return_value = []
    return database


class ConfiguredServiceTests(TestCase):
    """Exercise production authentication with an ephemeral test key."""

    def setUp(self):
        config = patch.dict(
            "os.environ",
            {
                "PUBLIC_ORIGIN": "https://game.example",
                "AUTH_SESSION_KEY": secrets.token_hex(32),
            },
        )
        config.start()
        self.addCleanup(config.stop)


class CreateAppTests(ConfiguredServiceTests):
    """Wire the sessions routes, indexes and identity into one Flask app."""

    def test_default_identity_is_signed_out(self):
        """Reject anonymous requests even when the service is healthy."""
        database = fake_database()
        database.client.admin.command.return_value = {"ok": 1.0}
        client = service.create_app(database).test_client()
        self.assertEqual(client.get("/health").status_code, 200)
        response = client.post("/api/sessions")
        self.assertEqual(response.status_code, 401)

    def test_registers_session_routes_with_identity(self):
        """Serve the sessions API for an authenticated player."""
        database = fake_database()
        app = service.create_app(database, current_user_id=lambda: "alice")
        response = app.test_client().get("/api/sessions/leaderboard")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])
        self.assertIn("session_repository", app.extensions)
        database.__getitem__.assert_any_call("sessions")
        collection = database.__getitem__.return_value
        self.assertEqual(collection.create_index.call_count, 2)

    def test_connects_from_environment_without_database(self):
        """Open the configured database when none is injected."""
        database = fake_database()
        with patch.object(
            service.db, "connect", return_value=(database.client, database)
        ) as cm:
            service.create_app()
        cm.assert_called_once_with()


class HealthTests(ConfiguredServiceTests):
    """Report database reachability for container and deploy checks."""

    def health(self, database):
        """Call /health on an app built around the given database."""
        return service.create_app(database).test_client().get("/health")

    def test_healthy_when_ping_succeeds(self):
        """Return 200 when MongoDB answers ok."""
        database = fake_database()
        database.client.admin.command.return_value = {"ok": 1.0}
        response = self.health(database)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_unhealthy_when_ping_fails(self):
        """Return 503 when MongoDB answers but not ok."""
        database = fake_database()
        database.client.admin.command.return_value = {"ok": 0}
        self.assertEqual(self.health(database).status_code, 503)

    def test_unhealthy_when_server_unreachable(self):
        """Return 503 instead of crashing when MongoDB cannot be reached."""
        database = fake_database()
        database.client.admin.command.side_effect = ServerSelectionTimeoutError("x")
        response = self.health(database)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {"status": "database unavailable"})


class AddressTests(TestCase):
    """Read where the development server listens."""

    def test_defaults(self):
        """Listen locally on the backend port when unset or blank."""
        expected = (service.DEFAULT_HOST, service.DEFAULT_PORT)
        self.assertEqual(service.address({}), expected)
        self.assertEqual(service.address({"HOST": " ", "PORT": ""}), expected)

    def test_reads_environment(self):
        """Use HOST and PORT from the given mapping or os.environ."""
        self.assertEqual(
            service.address({"HOST": "0.0.0.0", "PORT": "8000"}), ("0.0.0.0", 8000)
        )
        with patch.dict("os.environ", {"HOST": "0.0.0.0", "PORT": "9000"}, clear=True):
            self.assertEqual(service.address(), ("0.0.0.0", 9000))

    def test_rejects_invalid_port(self):
        """Fail fast on a port that is not a number."""
        with self.assertRaises(ValueError):
            service.address({"PORT": "http"})


class MainTests(TestCase):
    """Start the development server at the configured address."""

    def test_main_runs_app(self):
        """Build the app and run it on HOST and PORT."""
        with patch.object(service, "create_app") as factory, patch.dict(
            "os.environ", {"HOST": "0.0.0.0", "PORT": "5050"}, clear=True
        ):
            service.main()
        factory.return_value.run.assert_called_once_with(host="0.0.0.0", port=5050)
