"""Verify the standalone backend service without opening a database connection."""

from unittest import TestCase
from unittest.mock import MagicMock, patch

from pymongo.errors import ServerSelectionTimeoutError

from backend import app as service


def fake_database():
    """Return a database mock whose sessions collection is empty."""
    database = MagicMock()
    database.__getitem__.return_value.find.return_value = []
    return database


class CreateAppTests(TestCase):
    """Wire the sessions routes, indexes and identity into one Flask app."""

    def test_default_identity_is_signed_out(self):
        """Reject session requests until real authentication is connected."""
        self.assertIsNone(service.signed_out())
        client = service.create_app(fake_database()).test_client()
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
        database.__getitem__.assert_called_with("sessions")
        collection = database.__getitem__.return_value
        self.assertEqual(collection.create_index.call_count, 2)

    def test_connects_from_environment_without_database(self):
        """Open the configured database when none is injected."""
        database = fake_database()
        with patch.object(service.db, "connect", return_value=(None, database)) as cm:
            service.create_app()
        cm.assert_called_once_with()


class HealthTests(TestCase):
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
