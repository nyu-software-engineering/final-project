"""Server-side rules for one authenticated Digital Descent session."""

from abc import abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol

from backend.game_sessions import SessionState, Turn, validate_id
from backend.session_repository import SessionConflict, SessionRepository

from .catalog import QUESTIONS

ROUND_SECONDS = (30, 30, 25, 25, 25, 20, 20)
WIN_SCORE = 500


def utc_now() -> datetime:
    """Use the server's UTC clock for all deadline decisions."""
    return datetime.now(timezone.utc)


class DeadlineStore(Protocol):
    """Trusted, durable, insert-once UTC deadlines keyed by unique turn ID."""

    @abstractmethod
    def get(self, turn_id: str) -> datetime | None:
        """Read the original deadline, or None for an unopened turn."""

    @abstractmethod
    def get_or_create(self, turn_id: str, proposed: datetime) -> datetime:
        """Atomically return the winning stored deadline, including on retry."""


@dataclass(frozen=True)
class OpenRound:
    """Public round information safe to send to the frontend."""

    round_number: int
    turn_id: str
    prompt: str
    deadline: datetime


@dataclass(frozen=True)
class Receipt:
    """Stable result as of this particular turn, including on replay."""

    turn_id: str
    points: int
    total_score: int
    outcome: str


def _receipt(state: SessionState, turn_id: str) -> Receipt | None:
    total = 0
    for number, turn in enumerate(state.turns, start=1):
        total += turn.points
        if turn.turn_id == turn_id:
            outcome = "playing"
            if number == len(QUESTIONS):
                outcome = "won" if total >= WIN_SCORE else "lost"
            return Receipt(turn_id, turn.points, total, outcome)
    return None


class RoundConflict(ValueError):
    """The requested round cannot be played in this session state."""


@dataclass(frozen=True)
class PlayerGame:
    """Bind trusted dependencies and authenticated owner to one session."""

    session_id: str
    owner_id: str
    repository: SessionRepository
    deadlines: DeadlineStore
    clock: Callable[[], datetime] = utc_now

    def __post_init__(self):
        validate_id(self.session_id)
        validate_id(self.owner_id)

    def _load(self) -> SessionState:
        state = self.repository.get_session(self.session_id, owner_id=self.owner_id)
        if state is None:
            raise LookupError("Session not found")
        return state

    def _state(self) -> SessionState:
        state = self._load()
        if state.completed_turns == len(QUESTIONS) and state.status == "active":
            try:
                self.repository.complete_session(self.session_id)
            except SessionConflict:
                if self._load().status != "completed":
                    raise
        return state

    def _turn_id(self, number: int) -> str:
        return f"{self.session_id}:v1:{number}"

    def open_round(self, number: int) -> OpenRound | Receipt:
        """Open or resume the requested round, settling an elapsed deadline."""
        if isinstance(number, bool) or not isinstance(number, int):
            raise ValueError("Expected an integer round number")
        if not 1 <= number <= len(QUESTIONS):
            raise ValueError("Expected a round number from 1 to 7")
        state = self._state()
        turn_id = self._turn_id(number)
        if receipt := _receipt(state, turn_id):
            return receipt
        if state.status != "active" or number != state.completed_turns + 1:
            raise RoundConflict("Round out of sequence")
        now = self.clock()
        deadline = self.deadlines.get_or_create(
            turn_id, now + timedelta(seconds=ROUND_SECONDS[number - 1])
        )
        if self.clock() >= deadline:
            return self._settle(number, 0)
        return OpenRound(number, turn_id, QUESTIONS[number - 1].prompt, deadline)

    def submit(self, payload: dict) -> Receipt:
        """Score an open turn using only the submitted ID and free text."""
        if not isinstance(payload, dict) or payload.keys() != {"turn_id", "answer"}:
            raise ValueError("Expected exactly turn_id and answer")
        turn_id = payload["turn_id"]
        validate_id(turn_id)
        state = self._state()
        if receipt := _receipt(state, turn_id):
            return receipt
        number = state.completed_turns + 1
        if (
            state.status != "active"
            or number > len(QUESTIONS)
            or turn_id != self._turn_id(number)
        ):
            raise RoundConflict("Unexpected turn")
        deadline = self.deadlines.get(turn_id)
        if deadline is None:
            raise RoundConflict("Open the round first")
        if self.clock() >= deadline:
            return self._settle(number, 0)
        answer = payload["answer"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Expected a nonblank text answer")
        return self._settle(number, QUESTIONS[number - 1].score(answer))

    def _settle(self, number: int, points: int) -> Receipt:
        turn_id = self._turn_id(number)
        turn = Turn(turn_id, QUESTIONS[number - 1].key, points)
        try:
            self.repository.record_points(self.session_id, turn)
        except SessionConflict:
            if receipt := _receipt(self._state(), turn_id):
                return receipt
            raise
        receipt = _receipt(self._state(), turn_id)
        if receipt is None:
            raise RuntimeError("Acknowledged turn unavailable on readback")
        return receipt
