"""Verify MongoDB commands without opening a database connection."""

from dataclasses import replace
from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import Mock

from backend.game_sessions import Turn, create_session
from backend.session_repository import SessionConflict, SessionRepository


class RepositoryTests(TestCase):
    """Check the collection boundary, including atomic write conditions."""

    def setUp(self):
        self.collection = Mock(spec_set=["insert_one", "find_one", "update_one"])
        self.collection.update_one.return_value.matched_count = 1
        self.repo = SessionRepository(self.collection)
        self.state = create_session("player")
        self.active = {"_id": "game", "status": "active", "completed_at": None}

    def test_insert_and_load(self):
        """Use the session ID as MongoDB's unique key and restore the snapshot."""
        self.repo.save_new(self.state)
        document = {
            "_id": self.state.session_id,
            "user_id": "player",
            "started_at": self.state.started_at,
            "completed_at": None,
            "status": "active",
            "turns": [],
            "completed_turns": 0,
            "total_score": 0,
        }
        self.collection.insert_one.assert_called_once_with(document)
        self.collection.find_one.return_value = document
        self.assertEqual(self.repo.get_session(self.state.session_id), self.state)
        self.collection.find_one.assert_called_once_with({"_id": self.state.session_id})

    def test_insert_cannot_bypass_progress_checks(self):
        """Only a fresh session can enter through insert_one."""
        with self.assertRaises(ValueError):
            self.repo.save_new(replace(self.state, turns=(Turn("t", "q", 5),)))
        with self.assertRaises(ValueError):
            self.repo.save_new(replace(self.state, completed_at=self.state.started_at))
        self.collection.insert_one.assert_not_called()

    def test_owner_scoped_lookup(self):
        """Include the owner in the database filter for player requests."""
        self.collection.find_one.return_value = None
        self.assertIsNone(self.repo.get_session("game", owner_id="other"))
        self.collection.find_one.assert_called_once_with(
            {"_id": "game", "user_id": "other"}
        )

    def test_missing_session(self):
        """An unknown ID returns no snapshot."""
        self.collection.find_one.return_value = None
        self.assertIsNone(self.repo.get_session("missing"))

    def test_load_completed(self):
        """Restore BSON dates and per-turn awards."""
        self.collection.find_one.return_value = {
            "_id": "game",
            "user_id": "p",
            "started_at": datetime(2026, 1, 1),
            "completed_at": datetime(2026, 1, 2),
            "status": "completed",
            "turns": [{"turn_id": "t", "question_id": "q", "points": 9}],
            "total_score": 9,
            "completed_turns": 1,
        }
        state = self.repo.get_session("game")
        self.assertEqual(state.status, "completed")
        self.assertEqual(state.completed_at, datetime(2026, 1, 2, tzinfo=timezone.utc))
        self.assertEqual(state.turns, (Turn("t", "q", 9),))
        self.assertEqual((state.total_score, state.completed_turns), (9, 1))

    def test_atomic_award(self):
        """The duplicate and completion checks must be in the write itself."""
        self.repo.record_points("game", Turn("t", "q", 7))
        self.collection.update_one.assert_called_once_with(
            {**self.active, "turns.turn_id": {"$ne": "t"}},
            {
                "$push": {"turns": {"turn_id": "t", "question_id": "q", "points": 7}},
                "$inc": {"total_score": 7, "completed_turns": 1},
            },
            upsert=False,
        )

    def test_atomic_completion(self):
        """Only active games can acquire a completion timestamp."""
        self.repo.complete_session("game")
        self.collection.update_one.assert_called_once_with(
            self.active,
            {"$set": {"status": "completed"}, "$currentDate": {"completed_at": True}},
            upsert=False,
        )

    def test_duplicate_turn_conflicts_even_with_changed_award(self):
        """A retry must check the same turn ID regardless of points or question."""
        self.repo.record_points("game", Turn("t", "q", 7))
        self.collection.update_one.return_value.matched_count = 0
        with self.assertRaises(SessionConflict):
            self.repo.record_points("game", Turn("t", "other", 99))
        writes = self.collection.update_one.call_args_list
        self.assertEqual(len(writes), 2)
        for write in writes:
            self.assertEqual(
                write.args[0], {**self.active, "turns.turn_id": {"$ne": "t"}}
            )
        self.collection.insert_one.assert_not_called()

    def test_completed_game_rejects_awards_and_repeat_completion(self):
        """Simulate the active filter no longer matching after completion."""
        self.repo.complete_session("game")
        self.collection.update_one.reset_mock()
        self.collection.update_one.return_value.matched_count = 0
        with self.assertRaises(SessionConflict):
            self.repo.record_points("game", Turn("t", "q", 0))
        with self.assertRaises(SessionConflict):
            self.repo.complete_session("game")
        self.assertEqual(self.collection.update_one.call_count, 2)
        self.collection.insert_one.assert_not_called()

    def test_reject_query_objects(self):
        """Identifiers must be strings even when supplied at runtime."""
        with self.assertRaises(ValueError):
            self.repo.complete_session({"$ne": "game"})
        self.collection.update_one.assert_not_called()
