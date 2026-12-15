"""Exercise session HTTP requests with the real repository and a mock collection."""

from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import Mock

from flask import Flask

from backend.game_sessions import create_session
from backend.session_repository import SessionRepository
from backend.session_routes import create_session_blueprint


class SessionRouteTests(TestCase):
    """Keep identity under server control for each request."""

    def setUp(self):
        app = Flask(__name__)
        app.testing = True
        self.collection = Mock(spec_set=["find", "find_one", "insert_one"])
        self.identity = Mock(return_value="alice")
        app.register_blueprint(
            create_session_blueprint(SessionRepository(self.collection), self.identity)
        )
        self.client = app.test_client()
        self.path = "/api/sessions"
        self.game_id = create_session("alice").session_id
        self.url = f"{self.path}/{self.game_id}"

    def test_history(self):
        """Query only the authenticated player's finished games and expose summaries."""
        self.collection.find.return_value = iter(
            [
                {
                    "_id": "new",
                    "total_score": 0,
                    "completed_at": datetime(2026, 12, 2),
                },
                {
                    "_id": "old",
                    "total_score": 12,
                    "completed_at": datetime(2026, 12, 1, tzinfo=timezone.utc),
                },
            ]
        )
        response = self.client.get(
            f"{self.path}/history", headers={"X-User-ID": "mallory"}
        )
        self.collection.find.assert_called_once_with(
            {"user_id": "alice", "status": "completed", "completed_at": {"$ne": None}},
            {"_id": 1, "total_score": 1, "completed_at": 1},
            sort=[("completed_at", -1), ("_id", 1)],
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        self.assertEqual(
            response.json,
            [
                {
                    "session_id": "new",
                    "total_score": 0,
                    "completed_at": "2026-12-02T00:00:00+00:00",
                },
                {
                    "session_id": "old",
                    "total_score": 12,
                    "completed_at": "2026-12-01T00:00:00+00:00",
                },
            ],
        )

    def test_history_rejects_anonymous_and_owner_override(self):
        """Reject anonymous and scoped requests before querying storage."""
        url = f"{self.path}/history"
        self.identity.return_value = None
        self.assertEqual(self.client.get(url).status_code, 401)
        self.identity.return_value = "bob"
        self.assertEqual(self.client.get(url + "?user_id=alice").status_code, 400)
        self.collection.find.assert_not_called()

    def _seed_history(self):
        """Apply equality and $ne filters to a shared set of session documents."""
        game = {
            "_id": "alice-done",
            "user_id": "alice",
            "status": "completed",
            "completed_at": datetime(2026, 12, 1),
            "total_score": 12,
        }
        games = [
            game,
            dict(game, _id="playing", status="active", completed_at=None),
            dict(game, _id="missing-date", completed_at=None),
            dict(game, _id="still-active", status="active"),
            dict(game, _id="bob-done", user_id="bob", total_score=45),
        ]

        def find(query, *_args, **_kwargs):
            return [
                row
                for row in games
                if all(
                    (
                        row[key] != value["$ne"]
                        if isinstance(value, dict)
                        else row[key] == value
                    )
                    for key, value in query.items()
                )
            ]

        self.collection.find.side_effect = find

    def test_history_excludes_unfinished_games(self):
        """Require both completed status and a completion timestamp."""
        self._seed_history()
        response = self.client.get(f"{self.path}/history")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["session_id"] for row in response.json], ["alice-done"])

    def test_history_empty_for_new_player(self):
        """Other players' completed games do not populate a new player's history."""
        self._seed_history()
        self.identity.return_value = "cam"
        response = self.client.get(f"{self.path}/history")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, [])

    def test_history_is_private_across_requests(self):
        """Switch accounts on the same client and try spoofing the previous owner."""
        self._seed_history()
        url = f"{self.path}/history"
        self.assertEqual(self.client.get(url).json[0]["session_id"], "alice-done")
        self.identity.return_value = "bob"
        response = self.client.get(url, headers={"X-User-ID": "alice"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json,
            [
                {
                    "session_id": "bob-done",
                    "total_score": 45,
                    "completed_at": "2026-12-01T00:00:00+00:00",
                }
            ],
        )

    def test_start_and_read_progress(self):
        """Follow the creation URL and load an engine award from storage."""
        response = self.client.post(self.path, headers={"X-User-ID": "mallory"})
        self.assertEqual(response.status_code, 201)
        document = self.collection.insert_one.call_args.args[0]
        self.assertEqual(document["user_id"], "alice")
        self.assertEqual(response.location, f"{self.path}/{document['_id']}")
        self.assertEqual(response.json["total_score"], 0)
        self.assertEqual(response.json["status"], "active")
        self.assertIsNone(response.json["completed_at"])
        self.assertNotIn("user_id", response.json)
        self.assertTrue(response.cache_control.no_store)
        award = {"turn_id": "1", "question_id": "q", "points": 12}
        document.update(turns=[award], completed_turns=1, total_score=12)
        self.collection.find_one.return_value = document
        result = self.client.get(response.location)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            result.json,
            {
                **response.json,
                "turns": [award],
                "total_score": 12,
                "completed_turns": 1,
            },
        )
        self.assertTrue(result.cache_control.no_store)
        self.collection.find_one.assert_called_once_with(
            {"_id": document["_id"], "user_id": "alice"}
        )

    def test_completed_game(self):
        """A completed game remains readable by its owner."""
        result = self.client.post(self.path, json={})
        document = self.collection.insert_one.call_args.args[0]
        document.update(status="completed", completed_at=document["started_at"])
        self.collection.find_one.return_value = document
        state = self.client.get(result.location).json
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["completed_at"], document["completed_at"].isoformat())

    def test_missing_and_foreign_sessions_are_indistinguishable(self):
        """Even an incorrectly scoped repository response cannot leak a game."""
        response = self.client.post(self.path)
        self.identity.return_value = "bob"
        self.collection.find_one.return_value = None
        missing = self.client.get(response.location)
        self.assertEqual(missing.status_code, 404)
        self.collection.find_one.assert_called_once_with(
            {"_id": response.json["session_id"], "user_id": "bob"}
        )
        self.collection.find_one.return_value = (
            self.collection.insert_one.call_args.args[0]
        )
        foreign = self.client.get(response.location, headers={"X-User-ID": "alice"})
        self.assertEqual(foreign.status_code, 404)
        self.assertEqual(foreign.data, missing.data)

    def test_no_verified_identity(self):
        """A client header cannot authenticate either request."""
        for identity in (None, " "):
            self.identity.return_value = identity
            headers = {"X-User-ID": "alice"}
            self.assertEqual(
                self.client.post(self.path, headers=headers).status_code, 401
            )
            self.assertEqual(
                self.client.get(self.url, headers=headers).status_code, 401
            )
        self.assertFalse(self.collection.mock_calls)

    def test_invalid_inputs(self):
        """Reject malformed and client-controlled state before database access."""
        for body in ({"user_id": "bob"}, {"total_score": 10}, {"turns": []}, []):
            self.assertEqual(self.client.post(self.path, json=body).status_code, 400)
        malformed = self.client.post(
            self.path, data="{", content_type="application/json"
        )
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(self.client.get(self.path + "/bad-id").status_code, 400)
        self.assertEqual(self.client.get(self.url + "?user_id=bob").status_code, 400)
        self.assertFalse(self.collection.mock_calls)

    def test_no_public_game_updates(self):
        """Only game creation and reads are public operations."""
        self.assertEqual(
            self.client.patch(self.url, json={"points": 9}).status_code, 405
        )
        for suffix in ("/points", "/complete"):
            self.assertEqual(self.client.post(self.url + suffix).status_code, 404)
        self.assertFalse(self.collection.mock_calls)
