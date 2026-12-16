"""Exercise a full game through Flask with isolated, injectable persistence."""

import os
from datetime import datetime, timezone
from time import sleep
from unittest import TestCase, skipUnless
from unittest.mock import Mock
from uuid import uuid4

from backend import db
from backend.app import create_app
from backend.deadline_store import TURN_DEADLINES
from backend.game_engine.catalog import QUESTIONS


class GameIntegrationTests(TestCase):
    """Use the same HTTP assertions for collection doubles and local MongoDB."""

    def setUp(self):
        self.player = uuid4().hex
        self.identity = Mock(return_value=self.player)

    def _open(self, client, url):
        response = client.post(url, json={})
        self.assertEqual(response.status_code, 200)
        return response.json

    def _play(self, database, expire):
        client = create_app(
            database=database, current_user_id=self.identity
        ).test_client()
        created = client.post("/api/sessions", json={})
        self.assertEqual(created.status_code, 201)
        path = created.headers["Location"]
        self.assertEqual(client.get("/api/sessions/history").json, [])
        self.assertEqual(client.get("/api/sessions/leaderboard").json, [])
        total = 0
        for number, question in enumerate(QUESTIONS, 1):
            url = f"{path}/rounds/{number}/open"
            turn = self._open(client, url)
            self.assertEqual(turn["kind"], "round")
            self.assertEqual(turn["prompt"], question.prompt)
            self.assertEqual(turn["round_number"], number)
            self.assertEqual(client.post(url, json={}).json, turn)
            payload = {"turn_id": turn["turn_id"], "answer": question.tiers[-1][0]}
            if number == 6:
                expire(turn)
                result = client.post(url, json={})
                points = 0
            else:
                result = client.post(f"{path}/answers", json=payload)
                points = 100
            total += points
            self.assertEqual(result.status_code, 200)
            self.assertEqual(
                result.json,
                {
                    "kind": "receipt",
                    "turn_id": turn["turn_id"],
                    "points": points,
                    "total_score": total,
                    "outcome": "won" if number == 7 else "playing",
                },
            )
            payload["answer"] = question.tiers[0][0]
            self.assertEqual(
                client.post(f"{path}/answers", json=payload).json, result.json
            )
            progress = client.get(path).json
            self.assertEqual(progress["completed_turns"], number)
            self.assertEqual(progress["total_score"], total)
            self.assertEqual(
                progress["status"], "completed" if number == 7 else "active"
            )
        self._check_results(client, path)

    def _check_results(self, client, path):
        final = client.get(path).json
        self.assertTrue(final["completed_at"])
        self.assertEqual(len({t["turn_id"] for t in final["turns"]}), 7)
        self.assertEqual(
            client.get("/api/sessions/history").json,
            [
                {
                    "session_id": final["session_id"],
                    "total_score": 600,
                    "completed_at": final["completed_at"],
                }
            ],
        )
        self.assertEqual(
            client.get("/api/sessions/stats").json,
            {
                "total_games_played": 1,
                "highest_score": 600,
                "average_score": 600,
                "total_points_earned": 600,
            },
        )
        self.assertEqual(
            client.get("/api/sessions/leaderboard").json,
            [{"rank": 1, "user_id": self.player, "score": 600}],
        )
        self.identity.return_value = uuid4().hex
        self.assertEqual(client.get(path).status_code, 404)
        self.assertEqual(client.get("/api/sessions/history").json, [])
        self.assertEqual(
            client.get("/api/sessions/stats").json["total_games_played"], 0
        )

    @skipUnless(os.getenv("RUN_GAME_MONGO") == "1", "Local MongoDB opt-in")
    def test_live_game(self):
        """Use a fresh local database and let round six expire on the real clock."""
        name = f"game_test_{uuid4().hex}"
        client, database = db.connect(
            {"MONGO_URI": db.DEFAULT_URI, "MONGO_DB_NAME": name}
        )
        with client:
            self.assertTrue(db.ping(client))
            database.create_collection(db.SESSIONS)
            try:
                self._play(database, self._wait_until_expired)
                self.assertEqual(database[TURN_DEADLINES].count_documents({}), 7)
                saved = database[db.SESSIONS].find_one({"user_id": self.player})
                self.assertEqual(saved["completed_turns"], 7)
                self.assertEqual(saved["total_score"], 600)
            finally:
                client.drop_database(name)

    @staticmethod
    def _wait_until_expired(turn):
        deadline = datetime.fromisoformat(turn["deadline"])
        remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
        sleep(max(0, remaining) + 0.1)

    def test_game_with_collection_doubles(self):
        """Run the same route sequence offline with a controlled expired record."""
        sessions = Mock()
        deadlines = Mock()
        records = {}
        document = {}
        sessions.insert_one.side_effect = document.update
        sessions.find_one.side_effect = lambda query: (
            document if query.items() <= document.items() else None
        )

        def find(query, *_args, **_kwargs):
            owner = query.get("user_id", self.player)
            if document["status"] == query["status"] and document["user_id"] == owner:
                return [document]
            return []

        def update(_condition, changes, **_options):
            if "$push" in changes:
                document["turns"].append(changes["$push"]["turns"])
                for field, increment in changes["$inc"].items():
                    document[field] += increment
            else:
                document.update(changes["$set"])
                document["completed_at"] = datetime.now(timezone.utc)
            return Mock(matched_count=1)

        def upsert(query, changes, **_options):
            return records.setdefault(query["_id"], changes["$setOnInsert"])

        def expire(turn):
            records[turn["turn_id"]]["deadline"] = datetime.now(timezone.utc)

        sessions.update_one.side_effect = update
        sessions.find.side_effect = find
        primary = deadlines.with_options.return_value
        primary.find_one_and_update.side_effect = upsert
        primary.find_one.side_effect = lambda query: records.get(query["_id"])
        self._play({db.SESSIONS: sessions, TURN_DEADLINES: deadlines}, expire)
        self.assertEqual(sessions.update_one.call_count, 8)
