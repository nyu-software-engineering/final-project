"""Input checks for POST /assign."""

from datetime import date

from scheduler import DAYS


def _require_text(obj, key, where):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: '{key}' must be a non-empty string")
    return value


def _require_date(obj, key, where):
    text = _require_text(obj, key, where)
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError(f"{where}: '{key}' must be a YYYY-MM-DD date") from None


def _check_roommate(roommate, i):
    where = f"roommates[{i}]"
    if not isinstance(roommate, dict):
        raise ValueError(f"{where} must be an object")
    _require_text(roommate, "name", where)
    free_days = roommate.get("free_days")
    if not isinstance(free_days, list) or any(d not in DAYS for d in free_days):
        raise ValueError(f"{where}: 'free_days' must be a list of {', '.join(DAYS)}")


def _check_chore(chore, i):
    where = f"chores[{i}]"
    if not isinstance(chore, dict):
        raise ValueError(f"{where} must be an object")
    _require_text(chore, "name", where)
    times = chore.get("times_per_week")
    if isinstance(times, bool) or not isinstance(times, int) or not 1 <= times <= 7:
        raise ValueError(f"{where}: 'times_per_week' must be a whole number from 1 to 7")
    start = _require_date(chore, "start_date", where)
    end = _require_date(chore, "end_date", where)
    if end < start:
        raise ValueError(f"{where}: 'end_date' is before 'start_date'")


def validate_assign_request(data):
    """Raise ValueError with a readable message if the body is not usable."""
    if not isinstance(data, dict):
        raise ValueError("body must be a JSON object")
    roommates = data.get("roommates")
    chores = data.get("chores")
    if not isinstance(roommates, list):
        raise ValueError("'roommates' must be a list")
    if not isinstance(chores, list):
        raise ValueError("'chores' must be a list")

    for i, roommate in enumerate(roommates):
        _check_roommate(roommate, i)
    names = [r["name"] for r in roommates]
    if len(names) != len(set(names)):
        raise ValueError("roommate names must be unique")

    for i, chore in enumerate(chores):
        _check_chore(chore, i)
