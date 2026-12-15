"""Exercise authenticated player statistics with a simulated MongoDB cursor."""

from unittest import TestCase
from unittest.mock import Mock

from flask import Flask

from backend.session_repository import SessionRepository
from backend.session_routes import create_session_blueprint


class PlayerStatsTests(TestCase):
    """Check statistics and access through the session blueprint."""

    url = "/api/sessions/stats"

    def setUp(self):
        app = Flask(__name__)
        app.testing = True
        self.collection = Mock(spec_set=["find"])
        self.identity = Mock(return_value="alice")
        app.register_blueprint(
            create_session_blueprint(SessionRepository(self.collection), self.identity)
        )
        self.client = app.test_client()

    def test_completed_scores(self):
        """Include tied games and zero scores in the average."""
        self.collection.find.return_value = (
            {"total_score": score} for score in (0, 7, 7, -1)
        )
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        self.assertEqual(
            response.json,
            {
                "total_games_played": 4,
                "highest_score": 7,
                "average_score": 3.25,
                "total_points_earned": 13,
            },
        )
        self.collection.find.assert_called_once_with(
            {"user_id": "alice", "status": "completed", "completed_at": {"$ne": None}},
            {"_id": 0, "total_score": 1},
        )

    def test_empty_history(self):
        """Return a complete summary even before the first game."""
        self.collection.find.return_value = []
        self.assertEqual(
            self.client.get(self.url).json,
            {
                "total_games_played": 0,
                "highest_score": 0,
                "average_score": 0,
                "total_points_earned": 0,
            },
        )

    def test_mixed_sessions(self):
        """Count a zero-point finish while excluding unfinished and foreign games."""
        finished = {
            "user_id": "alice",
            "status": "completed",
            "completed_at": "2026-12-01",
        }
        games = [
            {**finished, "total_score": 0},
            {**finished, "user_id": "bob", "total_score": 90},
            {**finished, "status": "active", "completed_at": None, "total_score": 50},
            {**finished, "completed_at": None, "total_score": 60},
        ]

        def find(query, _projection):
            # Apply the actual repository predicates to the mixed session data.
            return (
                game
                for game in games
                if all(
                    (
                        game[key] is not None
                        if value == {"$ne": None}
                        else game[key] == value
                    )
                    for key, value in query.items()
                )
            )

        self.collection.find.side_effect = find
        for player, score in [("alice", 0), ("bob", 90)]:
            with self.subTest(player=player):
                self.identity.return_value = player
                self.assertEqual(
                    self.client.get(self.url).json,
                    {
                        "total_games_played": 1,
                        "highest_score": score,
                        "average_score": score,
                        "total_points_earned": score,
                    },
                )

    def test_negative_high(self):
        """Keep the best real score when every score is negative."""
        self.collection.find.return_value = [{"total_score": -2}, {"total_score": -5}]
        self.assertEqual(self.client.get(self.url).json["highest_score"], -2)

    def test_access_control(self):
        """Reject identity overrides and signed-out reads before querying."""
        self.assertEqual(self.client.get(self.url + "?user_id=bob").status_code, 400)
        self.identity.return_value = None
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.collection.find.assert_not_called()
