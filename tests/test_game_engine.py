"""Exercise Digital Descent rules with a shared ledger and a controlled clock."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from threading import Barrier, Lock
from unittest import TestCase
from unittest.mock import Mock, patch

from backend.game_engine import OpenRound, PlayerGame, Receipt, RoundConflict
from backend.game_engine.catalog import QUESTIONS, normalize
from backend.game_sessions import create_session
from backend.session_repository import SessionConflict


class MemoryLedger:
    """Model the existing repository's atomic operations for one test game."""

    def __init__(self):
        self.state = create_session("alice")
        self.lock = Lock()

    def get_session(self, session_id, *, owner_id):
        """Scope the immutable snapshot to its owner."""
        with self.lock:
            if (session_id, owner_id) == (self.state.session_id, self.state.user_id):
                return self.state
            return None

    def record_points(self, session_id, turn):
        """Accept only the first award for an active turn."""
        with self.lock:
            if (
                session_id != self.state.session_id
                or self.state.completed_at
                or any(old.turn_id == turn.turn_id for old in self.state.turns)
            ):
                raise SessionConflict
            self.state = replace(self.state, turns=(*self.state.turns, turn))

    def complete_session(self, session_id):
        """Complete an active game once."""
        with self.lock:
            if session_id != self.state.session_id or self.state.completed_at:
                raise SessionConflict
            self.state = replace(self.state, completed_at=datetime.now(timezone.utc))


class CatalogTests(TestCase):
    """Verify the scoring scale, normalization and production question keys."""

    def test_all_questions_and_aliases(self):
        """Every tier is reachable and each alias has a single meaning per prompt."""
        self.assertEqual(len({question.key for question in QUESTIONS}), 7)
        self.assertEqual(len({question.prompt for question in QUESTIONS}), 7)
        for question in QUESTIONS:
            seen = set()
            for points, aliases in zip(
                (10, 15, 30, 60, 85, 100), question.tiers, strict=True
            ):
                self.assertTrue(aliases)
                for alias in aliases:
                    with self.subTest(question=question.key, alias=alias):
                        self.assertEqual(normalize(alias), alias)
                        self.assertNotIn(alias, seen)
                        seen.add(alias)
                        self.assertEqual(question.score(alias.upper()), points)
            self.assertEqual(question.score("unlisted answer"), 0)

    def test_whitespace_and_punctuation(self):
        """Do not collapse distinct languages or accept partial matches."""
        for answer, score in [
            ("C", 15),
            ("C++", 30),
            ("c#", 60),
            (" C\t  SHARP ", 60),
            ("c sharp!", 0),
        ]:
            self.assertEqual(QUESTIONS[0].score(answer), score)


class EngineTests(TestCase):
    """Drive public operations including retries from independent workers."""

    def setUp(self):
        self.ledger = MemoryLedger()
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        deadlines = {}
        self.store = Mock(get=deadlines.get, get_or_create=deadlines.setdefault)
        self.game = PlayerGame(
            self.ledger.state.session_id,
            "alice",
            self.ledger,
            self.store,
            lambda: self.now,
        )

    def play(self, number, answer):
        """Open and answer one round."""
        prompt = self.game.open_round(number)
        return self.game.submit({"turn_id": prompt.turn_id, "answer": answer})

    def test_reopen_deadline_and_public_fields(self):
        """A new worker resumes the original clock and publishes no answer keys."""
        opened = self.game.open_round(1)
        self.assertIsInstance(opened, OpenRound)
        self.assertEqual(
            set(asdict(opened)), {"round_number", "turn_id", "prompt", "deadline"}
        )
        self.now += timedelta(seconds=29, microseconds=999999)
        self.assertEqual(replace(self.game).open_round(1), opened)
        self.assertEqual(self.play(1, "Python").points, 10)

    def test_timer_progression_all_timeouts(self):
        """Refresh settles at the deadline; elapsed time between rounds is free."""
        for number, seconds in enumerate([30, 30, 25, 25, 25, 20, 20], 1):
            self.now += timedelta(hours=1)
            prompt = self.game.open_round(number)
            self.assertEqual(prompt.deadline - self.now, timedelta(seconds=seconds))
            self.now = prompt.deadline
            result = self.game.open_round(number)
            self.assertEqual(result.points, 0)
            self.assertEqual(self.game.open_round(number), result)
        self.assertEqual(result.outcome, "lost")
        self.assertEqual(self.ledger.state.completed_turns, 7)

    def test_late_and_duplicate_submission(self):
        """An expired high-value answer cannot overwrite the zero-point receipt."""
        prompt = self.game.open_round(1)
        self.now = prompt.deadline + timedelta(microseconds=1)
        payload = {"turn_id": prompt.turn_id, "answer": "prolog"}
        expired = self.game.submit(payload)
        self.assertEqual(expired, Receipt(prompt.turn_id, 0, 0, "playing"))
        self.play(2, "ram")
        self.assertEqual(self.game.submit(payload), expired)
        self.assertEqual(self.ledger.state.completed_turns, 2)
        self.assertEqual(self.ledger.state.total_score, 15)

    def test_deadline_expires_during_store_access(self):
        """Opening a round across its deadline must return the timeout receipt."""
        opened = self.game.open_round(1)
        original = self.store.get_or_create

        def delayed_read(turn_id, proposed):
            self.now = opened.deadline
            return original(turn_id, proposed)

        self.store.get_or_create = delayed_read
        self.assertEqual(
            self.game.open_round(1), Receipt(opened.turn_id, 0, 0, "playing")
        )
        self.assertEqual(self.ledger.state.completed_turns, 1)

    def test_reject_bad_requests_and_score_injection(self):
        """Invalid input cannot change the score, deadline or current round."""
        prompt = self.game.open_round(1)
        payload = {"turn_id": prompt.turn_id, "answer": "prolog"}
        for field in ["points", "score", "total_score", "deadline", "user_id"]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.game.submit({**payload, field: 100})
        for invalid in [None, {}, {"answer": "prolog"}, {**payload, "turn_id": []}]:
            with self.assertRaises(ValueError):
                self.game.submit(invalid)
        for answer in [False, 100, None, [], {}, "", "   "]:
            with self.assertRaises(ValueError):
                self.game.submit({**payload, "answer": answer})
        self.assertEqual(self.ledger.state.completed_turns, 0)
        self.assertEqual(self.game.open_round(1), prompt)
        self.assertEqual(self.play(1, "100").points, 0)

    def test_order_and_identity(self):
        """Guessing a turn ID, a future round or another owner grants no award."""
        for invalid in [0, 8, True, 1.0, "1"]:
            with self.assertRaises(ValueError):
                self.game.open_round(invalid)
        with self.assertRaises(RoundConflict):
            self.game.open_round(2)
        with self.assertRaises(RoundConflict):
            self.game.submit({"turn_id": f"{self.game.session_id}:v1:1", "answer": "c"})
        prompt = self.game.open_round(1)
        with self.assertRaises(RoundConflict):
            self.game.submit({"turn_id": "foreign:v1:1", "answer": "prolog"})
        for owner in ["", None]:
            with self.assertRaises(ValueError):
                replace(self.game, owner_id=owner)
        other = replace(self.game, owner_id="another")
        with self.assertRaises(LookupError):
            other.open_round(1)
        with self.assertRaises(LookupError):
            other.submit({"turn_id": prompt.turn_id, "answer": "prolog"})
        self.assertEqual(self.ledger.state.completed_turns, 0)

    def test_threshold_and_final_replay(self):
        """Five perfect answers reach Core, but only round seven ends the game."""
        answers = ["prolog", "tpm", "fenwick tree", "timsort", "sctp", "?", "?"]
        for number, answer in enumerate(answers, 1):
            receipt = self.play(number, answer)
            self.assertEqual(receipt.outcome, "won" if number == 7 else "playing")
        self.assertEqual(receipt.total_score, 500)
        self.assertEqual(self.game.open_round(7), receipt)
        with self.assertRaises(RoundConflict):
            self.game.submit({"turn_id": "extra", "answer": "trial deletion"})
        self.assertEqual(self.ledger.state.status, "completed")

    def test_below_threshold(self):
        """495 points after seven turns falls short."""
        for number, answer in enumerate(
            ["prolog", "tpm", "fenwick tree", "timsort", "bgp", "rr", "?"], 1
        ):
            receipt = self.play(number, answer)
        self.assertEqual((receipt.total_score, receipt.outcome), (495, "lost"))

    def test_answer_timeout_race(self):
        """Two workers that read an active round return the same winning award."""
        opened = self.game.open_round(1)
        late = replace(self.game, clock=lambda: opened.deadline)
        barrier = Barrier(2, timeout=5)
        original = self.ledger.record_points

        def race(session_id, turn):
            barrier.wait()
            original(session_id, turn)

        with patch.object(self.ledger, "record_points", side_effect=race):
            with ThreadPoolExecutor(max_workers=2) as workers:
                answer = workers.submit(
                    self.game.submit, {"turn_id": opened.turn_id, "answer": "prolog"}
                )
                timeout = workers.submit(late.open_round, 1)
                self.assertEqual(answer.result(), timeout.result())
        self.assertIn(self.ledger.state.total_score, (0, 100))
        self.assertEqual(self.ledger.state.completed_turns, 1)

    def test_recover_final_write(self):
        """Replaying after an interrupted completion repairs a perfect game."""
        for number, question in enumerate(QUESTIONS[:-1], 1):
            self.play(number, question.tiers[-1][0])
        prompt = self.game.open_round(7)
        payload = {"turn_id": prompt.turn_id, "answer": "trial deletion"}
        with patch.object(self.ledger, "complete_session", side_effect=OSError):
            with self.assertRaises(OSError):
                self.game.submit(payload)
        self.assertEqual(self.ledger.state.status, "active")
        self.assertEqual(self.ledger.state.completed_turns, 7)
        result = replace(self.game).submit(payload)
        self.assertEqual((result.total_score, result.outcome), (700, "won"))
        self.assertEqual(self.ledger.state.status, "completed")

    def test_completion_race_and_unresolved_conflict(self):
        """Only an independently confirmed completion makes a conflict benign."""
        for number in range(1, 7):
            self.play(number, "?")
        prompt = self.game.open_round(7)
        payload = {"turn_id": prompt.turn_id, "answer": "?"}
        with patch.object(self.ledger, "complete_session", side_effect=SessionConflict):
            with self.assertRaises(SessionConflict):
                self.game.submit(payload)
        complete = self.ledger.complete_session

        def another_worker(session_id):
            complete(session_id)
            raise SessionConflict

        with patch.object(self.ledger, "complete_session", side_effect=another_worker):
            self.assertEqual(self.game.open_round(7).outcome, "lost")
        self.assertEqual(self.ledger.state.completed_turns, 7)

    def test_storage_failures_do_not_report_an_award(self):
        """A rejected or invisible write cannot be reported as a winning turn."""
        prompt = self.game.open_round(1)
        payload = {"turn_id": prompt.turn_id, "answer": "prolog"}
        with patch.object(self.ledger, "record_points", side_effect=SessionConflict):
            with self.assertRaises(SessionConflict):
                self.game.submit(payload)
        with patch.object(self.ledger, "record_points"):
            with self.assertRaises(RuntimeError):
                self.game.submit(payload)
        self.assertEqual(self.ledger.state.total_score, 0)

    def test_default_server_clock(self):
        """The integration entry point issues an aware UTC deadline."""
        game = PlayerGame(self.game.session_id, "alice", self.ledger, self.store)
        before = datetime.now(timezone.utc)
        deadline = game.open_round(1).deadline
        self.assertLessEqual(before + timedelta(seconds=30), deadline)
        latest = datetime.now(timezone.utc) + timedelta(seconds=30)
        self.assertLessEqual(deadline, latest)
