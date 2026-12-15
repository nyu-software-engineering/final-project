"""Test leaderboard ranking and access through the sessions blueprint."""

from unittest import TestCase
from unittest.mock import Mock

from flask import Flask

from backend.session_repository import SessionRepository
from backend.session_routes import create_session_blueprint


class LeaderboardTests(TestCase):
    """Exercise the real repository with a simulated MongoDB cursor."""

    def setUp(self):
        app = Flask(__name__)
        app.testing = True
        self.collection = Mock(spec_set=["find"])
        self.identity = Mock(return_value="alice")
        app.register_blueprint(
            create_session_blueprint(SessionRepository(self.collection), self.identity)
        )
        self.client = app.test_client()
        self.url = "/api/sessions/leaderboard"

    def test_best_scores_and_ties(self):
        """Keep each maximum and order tied players by ID."""
        self.collection.find.return_value = iter(
            [
                {"user_id": "bob", "total_score": 10},
                {"user_id": "alice", "total_score": 2},
                {"user_id": "zoe", "total_score": -3},
                {"user_id": "bob", "total_score": 4},
                {"user_id": "alice", "total_score": 10},
                {"user_id": "cam", "total_score": 0},
            ]
        )
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        self.assertEqual(
            response.json,
            [
                {"rank": 1, "user_id": "alice", "score": 10},
                {"rank": 1, "user_id": "bob", "score": 10},
                {"rank": 3, "user_id": "cam", "score": 0},
                {"rank": 4, "user_id": "zoe", "score": -3},
            ],
        )

    def test_only_completed_games_requested(self):
        """Require both completion markers and handle no finished games."""
        self.collection.find.return_value = []
        self.assertEqual(self.client.get(self.url).json, [])
        self.collection.find.assert_called_once_with(
            {"status": "completed", "completed_at": {"$ne": None}},
            {"_id": 0, "user_id": 1, "total_score": 1},
        )

    def test_requires_authentication(self):
        """Reject signed-out reads before querying the collection."""
        self.identity.return_value = None
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.collection.find.assert_not_called()
