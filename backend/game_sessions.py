"""Track game sessions independently of storage and engine rules."""

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True)
class Turn:
    """One engine award, identified within its session."""

    turn_id: str
    question_id: str
    points: int

    def __post_init__(self):
        validate_id(self.turn_id)
        validate_id(self.question_id)
        if not isinstance(self.points, int) or isinstance(self.points, bool):
            raise TypeError("Points must be an integer")


@dataclass(frozen=True)
class SessionState:
    """Immutable snapshot with totals derived from the recorded turns."""

    session_id: str
    user_id: str
    started_at: datetime
    turns: tuple[Turn, ...] = ()
    completed_at: datetime | None = None

    @property
    def status(self) -> str:
        """Report whether the engine has ended play."""
        return "completed" if self.completed_at is not None else "active"

    @property
    def total_score(self) -> int:
        """Sum awards exactly as supplied by the engine."""
        return sum(turn.points for turn in self.turns)

    @property
    def completed_turns(self) -> int:
        """Count recorded turns, including zero-point turns."""
        return len(self.turns)


def validate_id(value: str):
    """Require a nonempty string identifier."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("IDs must be nonempty strings")


def create_session(user_id: str) -> SessionState:
    """Start a new game with its own ID and empty turn history."""
    validate_id(user_id)
    return SessionState(
        session_id=str(uuid4()),
        user_id=user_id,
        started_at=datetime.now(timezone.utc),
    )
