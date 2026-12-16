"""Verify the backend factory through both registered blueprints."""

import gc
from unittest import TestCase
from unittest.mock import MagicMock, Mock, patch
from uuid import uuid4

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
        self.assertCountEqual(actual, expected)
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
