"""Check the gameplay boundary using real engine and repository adapters."""

from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import Mock
from uuid import uuid4

from flask import Flask
from pymongo.errors import AutoReconnect

from backend.deadline_store import MongoDeadlineStore
from backend.game_engine.catalog import QUESTIONS
from backend.game_sessions import create_session
from backend.gameplay_routes import create_gameplay_blueprint
from backend.session_repository import SessionRepository


class GameplayTests(TestCase):
    """Fake only the authenticated identity and MongoDB collection operations."""

    def setUp(self):
        self.identity = Mock(return_value="alice")
        self.sessions = Mock(spec_set=["insert_one", "find_one", "update_one"])
        repository = SessionRepository(self.sessions)
        state = create_session("alice")
        repository.save_new(state)
        self.document = self.sessions.insert_one.call_args.args[0]
        self.sessions.find_one.side_effect = self._find
        self.sessions.update_one.side_effect = self._update

        collection = Mock()
        deadlines = collection.with_options.return_value
        self.records = {}
        deadlines.find_one_and_update.side_effect = self._insert
        deadlines.find_one.side_effect = lambda query: self.records.get(query["_id"])
        app = Flask(__name__)
        app.testing = True
        app.register_blueprint(
            create_gameplay_blueprint(
                repository, MongoDeadlineStore(collection), self.identity
            )
        )
        self.client = app.test_client()
        self.base = f"/api/sessions/{state.session_id}"
        self.first = f"{self.base}/rounds/1/open"

    @property
    def answers(self):
        """Build the submission URL for this test session."""
        return f"{self.base}/answers"

    def _find(self, query):
        if all(self.document[key] == value for key, value in query.items()):
            return self.document
        return None

    def _update(self, condition, changes, *, upsert):
        self.assertFalse(upsert)
        self.assertEqual(condition["_id"], self.document["_id"])
        if "$push" in changes:
            self.document["turns"].append(changes["$push"]["turns"])
        else:
            self.document["completed_at"] = datetime.now(timezone.utc)
        return Mock(matched_count=1)

    def _insert(self, query, changes, **_options):
        return self.records.setdefault(query["_id"], changes["$setOnInsert"])

    def _answer(self, turn_id, answer="Python"):
        return self.client.post(
            self.answers, json={"turn_id": turn_id, "answer": answer}
        )

    def _check_error(self, response, code):
        self.assertEqual(response.status_code, code)
        self.assertEqual(set(response.json), {"error"})
        self.assertTrue(response.cache_control.private)
        self.assertTrue(response.cache_control.no_store)

    def test_open_and_replay(self):
        """Expose only the prompt and stable turn information before scoring."""
        response = self.client.post(self.first, json={})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cache_control.no_store)
        data = response.json
        turn_id = data["turn_id"]
        self.assertEqual(
            data,
            {
                "kind": "round",
                "round_number": 1,
                "turn_id": turn_id,
                "prompt": QUESTIONS[0].prompt,
                "deadline": self.records[turn_id]["deadline"].isoformat(),
            },
        )
        self.assertEqual(self.client.post(self.first, json={}).json, data)
        result = self._answer(turn_id, "  PYTHON  ")
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.cache_control.private)
        self.assertEqual(
            result.json,
            {
                "kind": "receipt",
                "turn_id": turn_id,
                "points": 10,
                "total_score": 10,
                "outcome": "playing",
            },
        )
        self.assertEqual(self._answer(turn_id, "changed").json, result.json)
        self.assertEqual(self.client.post(self.first, json={}).json, result.json)
        self.sessions.update_one.assert_called_once()

    def test_sign_in_required(self):
        """Reject missing identity even if a request supplies a player header."""
        for identity in (None, " ", 42):
            self.identity.return_value = identity
            for path in (self.first, self.answers):
                result = self.client.post(path, json={}, headers={"X-User-ID": "alice"})
                self._check_error(result, 401)
        self.sessions.find_one.assert_not_called()

    def test_owner_only(self):
        """Both operations hide foreign games and never touch their deadlines."""
        self.identity.return_value = "other"
        foreign = self.client.post(self.first, json={})
        self._check_error(foreign, 404)
        self.sessions.find_one.assert_called_once_with(
            {"_id": self.document["_id"], "user_id": "other"}
        )
        self._check_error(self._answer("turn"), 404)
        self.identity.return_value = "alice"
        missing = self.client.post(f"/api/sessions/{uuid4()}/rounds/1/open", json={})
        self._check_error(missing, 404)
        self.assertEqual(missing.json, foreign.json)
        self.assertFalse(self.records)
        self.sessions.update_one.assert_not_called()

    def test_invalid_requests(self):
        """Reject overrides, invalid identifiers, wrong media types and malformed JSON."""
        for path in (self.first, self.answers):
            self._check_error(self.client.post(path + "?points=100", json={}), 400)
            self._check_error(self.client.post(path, data="{}"), 400)
            self._check_error(
                self.client.post(path, data="{", content_type="application/json"), 400
            )
            self.assertEqual(self.client.get(path).status_code, 405)
        for number in ("0", "-1", "8", "x"):
            self._check_error(
                self.client.post(f"{self.base}/rounds/{number}/open", json={}), 400
            )
        self._check_error(
            self.client.post("/api/sessions/invalid/rounds/1/open", json={}), 400
        )
        self._check_error(self.client.post(self.first, json={"user_id": "alice"}), 400)
        turn_id = self.client.post(self.first, json={}).json["turn_id"]
        for payload in (
            [],
            {},
            {"turn_id": turn_id, "answer": "Python", "points": 100},
        ):
            self._check_error(self.client.post(self.answers, json=payload), 400)
        for value in ("  ", 3, None):
            self._check_error(self._answer(turn_id, value), 400)
        self.sessions.update_one.assert_not_called()

    def test_conflicts(self):
        """Wrong sequence and unopened turns are conflicts, not invalid payloads."""
        self._check_error(self.client.post(f"{self.base}/rounds/2/open", json={}), 409)
        self._check_error(self._answer("unexpected"), 409)
        self._check_error(self._answer(self.document["_id"] + ":v1:1"), 409)

    def test_timeout(self):
        """Late answers and timeout checks share one zero-point receipt."""
        turn_id = self.client.post(self.first, json={}).json["turn_id"]
        self.records[turn_id]["deadline"] = datetime.now(timezone.utc) - timedelta(
            seconds=1
        )
        late = self._answer(turn_id)
        self.assertEqual(late.json["points"], 0)
        self.assertEqual(self.client.post(self.first, json={}).json, late.json)
        self.sessions.update_one.assert_called_once()

    def test_reopen_expired_round(self):
        """An idle tab may settle a turn without submitting any text."""
        turn_id = self.client.post(self.first, json={}).json["turn_id"]
        self.records[turn_id]["deadline"] = datetime(2000, 1, 1, tzinfo=timezone.utc)
        receipt = self.client.post(self.first, json={}).json
        self.assertEqual(receipt["kind"], "receipt")
        self.assertEqual(receipt["points"], 0)
        self.assertEqual(receipt["turn_id"], turn_id)

    def test_storage_errors(self):
        """Unconfirmed writes and read failures never produce an award."""
        turn_id = self.client.post(self.first, json={}).json["turn_id"]
        self.sessions.update_one.side_effect = None
        for matched in (0, 1):
            self.sessions.update_one.return_value = Mock(matched_count=matched)
            self._check_error(self._answer(turn_id), 503)
        self.sessions.find_one.side_effect = AutoReconnect("private detail")
        failure = self.client.post(self.first, json={})
        self._check_error(failure, 503)
        self.assertNotIn("private detail", failure.json["error"])

    def test_final_receipt(self):
        """The engine finalizes the seventh turn and old receipts retain their totals."""
        turns = []
        for number, question in enumerate(QUESTIONS, start=1):
            path = f"{self.base}/rounds/{number}/open"
            turn = self.client.post(path, json={}).json
            turns.append(turn["turn_id"])
            receipt = self._answer(turns[-1], question.tiers[-1][0]).json
        self.assertEqual(receipt["outcome"], "won")
        self.assertEqual(receipt["total_score"], 700)
        self.assertIsNotNone(self.document["completed_at"])
        self.assertEqual(self._answer(turns[-1]).json, receipt)
        self.assertEqual(self._answer(turns[0]).json["total_score"], 100)
        self.assertEqual(self.sessions.update_one.call_count, 8)
