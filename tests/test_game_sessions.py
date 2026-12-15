"""Test immutable session snapshots and engine awards."""

from dataclasses import FrozenInstanceError, replace
from datetime import timedelta, timezone
from unittest import TestCase
from uuid import UUID

from backend.game_sessions import SessionState, Turn, create_session


class SessionTests(TestCase):
    """Verify session creation, derived properties and input validation."""

    def setUp(self):
        self.state = create_session("player")

    def test_unique_session_ids(self):
        """Two games for the same player receive distinct UUIDs."""
        other = create_session("player")
        self.assertNotEqual(UUID(self.state.session_id), UUID(other.session_id))

    def test_initial_state(self):
        """The factory returns an active, empty snapshot directly."""
        self.assertIsInstance(self.state, SessionState)
        self.assertEqual(self.state.user_id, "player")
        self.assertEqual(self.state.status, "active")
        self.assertEqual(self.state.started_at.tzinfo, timezone.utc)
        self.assertIsNone(self.state.completed_at)
        self.assertEqual(self.state.turns, ())
        self.assertEqual(self.state.completed_turns, 0)
        self.assertEqual(self.state.total_score, 0)

    def test_score_and_turn_count(self):
        """Count zero awards and repeated questions, and sum signed points."""
        turns = (Turn("1", "a", 17), Turn("2", "b", 0), Turn("3", "a", -2))
        state = replace(self.state, turns=turns)
        self.assertEqual(state.total_score, 15)
        self.assertEqual(state.completed_turns, 3)
        self.assertEqual(state.status, "active")

    def test_completed_status(self):
        """A completion timestamp marks the snapshot as completed."""
        end = self.state.started_at + timedelta(minutes=1)
        completed = replace(self.state, completed_at=end)
        self.assertEqual(completed.status, "completed")
        self.assertEqual(self.state.status, "active")

    def test_snapshots_are_immutable(self):
        """Neither the turn history nor an individual award can be edited."""
        state = replace(self.state, turns=(Turn("1", "a", 5),))
        with self.assertRaises(FrozenInstanceError):
            state.turns = ()
        with self.assertRaises(FrozenInstanceError):
            state.turns[0].points = 9

    def test_invalid_identifiers(self):
        """Reject blank and non-string user, turn and question IDs."""
        for value in ("", "  ", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(value)
                with self.assertRaises(ValueError):
                    Turn(value, "q", 1)
                with self.assertRaises(ValueError):
                    Turn("1", value, 1)

    def test_invalid_points(self):
        """Reject booleans and other noninteger awards."""
        for points in (True, False, "10", 1.5, None):
            with self.subTest(points=points):
                with self.assertRaises(TypeError):
                    Turn("1", "q", points)
