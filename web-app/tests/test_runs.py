"""Unit tests for game session persistence and history."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest
from bson import ObjectId
from pymongo import DESCENDING, ReturnDocument
from pymongo.errors import PyMongoError

from data.errors import (
    DataStoreError,
    InvalidDataError,
    RunConflictError,
    RunNotFoundError,
    UserNotFoundError,
)
from data.runs import complete_run, create_run, get_game_history, get_run


def sample_result():
    """Return an independent valid game result."""
    return {
        "score": 150,
        "bananas_collected": 10,
        "xp_awarded": 100,
    }


def test_create_run():
    """Create an active game session for an existing player."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}

    run = create_run(db, user_id, 12345, "1.0", "level-1")

    assert isinstance(run["_id"], ObjectId)
    assert run["user_id"] == user_id
    assert run["seed"] == 12345
    assert run["rules_version"] == "1.0"
    assert run["level_id"] == "level-1"
    assert run["status"] == "active"
    assert isinstance(run["started_at"], datetime)
    assert run["started_at"].utcoffset().total_seconds() == 0
    assert "result" not in run
    assert "completed_at" not in run

    db.users.find_one.assert_called_once_with(
        {"_id": user_id},
        {"_id": 1},
    )
    db.runs.insert_one.assert_called_once_with(run)


def test_create_run_unique_identifiers():
    """Separate game sessions receive different identifiers."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}

    first = create_run(db, user_id, 123, "1.0", "level-1")
    second = create_run(db, user_id, 123, "1.0", "level-1")

    assert first["_id"] != second["_id"]
    assert db.runs.insert_one.call_count == 2


def test_create_run_missing_user():
    """Reject sessions belonging to nonexistent players."""
    db = MagicMock()
    db.users.find_one.return_value = None

    with pytest.raises(UserNotFoundError):
        create_run(db, ObjectId(), 123, "1.0", "level-1")

    db.runs.insert_one.assert_not_called()


def test_create_run_invalid_user_id():
    """Reject invalid player identifiers."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        create_run(db, "invalid", 123, "1.0", "level-1")

    db.users.find_one.assert_not_called()
    db.runs.insert_one.assert_not_called()


@pytest.mark.parametrize(
    "seed",
    [None, True, False, "123", 1.5, 2**63, -(2**63) - 1],
)
def test_create_run_invalid_seed(seed):
    """Reject invalid seeds before accessing MongoDB."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        create_run(db, ObjectId(), seed, "1.0", "level-1")

    db.users.find_one.assert_not_called()
    db.runs.insert_one.assert_not_called()


@pytest.mark.parametrize("seed", [0, -1, -(2**63), 2**63 - 1])
def test_create_run_valid_seed_boundaries(seed):
    """Accept supported signed integer boundaries."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}

    run = create_run(db, user_id, seed, "1.0", "level-1")

    assert run["seed"] == seed


@pytest.mark.parametrize(
    "rules_version,level_id",
    [
        ("", "level-1"),
        ("   ", "level-1"),
        (None, "level-1"),
        (123, "level-1"),
        ("1.0", ""),
        ("1.0", "   "),
        ("1.0", None),
        ("1.0", 123),
    ],
)
def test_create_run_invalid_metadata(rules_version, level_id):
    """Reject missing or invalid game metadata."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        create_run(db, ObjectId(), 123, rules_version, level_id)

    db.runs.insert_one.assert_not_called()


def test_create_run_trims_metadata():
    """Remove surrounding whitespace from game metadata."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}

    run = create_run(db, user_id, 123, " 1.0 ", " level-1 ")

    assert run["rules_version"] == "1.0"
    assert run["level_id"] == "level-1"


def test_create_run_database_failure():
    """Translate game insertion failures into application errors."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}
    db.runs.insert_one.side_effect = PyMongoError("Write failed")

    with pytest.raises(DataStoreError) as error:
        create_run(db, user_id, 123, "1.0", "level-1")

    assert isinstance(error.value.__cause__, PyMongoError)


def test_get_run():
    """Retrieve a session using both run and player identifiers."""
    db = MagicMock()
    run_id = ObjectId()
    user_id = ObjectId()

    expected = {
        "_id": run_id,
        "user_id": user_id,
        "status": "active",
    }

    db.runs.find_one.return_value = expected

    assert get_run(db, run_id, user_id) == expected

    db.runs.find_one.assert_called_once_with({"_id": run_id, "user_id": user_id})


def test_get_run_missing_or_unowned():
    """Return None when no owned session matches the query."""
    db = MagicMock()
    db.runs.find_one.return_value = None

    assert get_run(db, ObjectId(), ObjectId()) is None


@pytest.mark.parametrize(
    "run_id,user_id",
    [
        ("invalid", ObjectId()),
        (ObjectId(), "invalid"),
        (None, ObjectId()),
        (ObjectId(), None),
    ],
)
def test_get_run_invalid_identifiers(run_id, user_id):
    """Reject invalid identifiers before querying MongoDB."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        get_run(db, run_id, user_id)

    db.runs.find_one.assert_not_called()


def test_get_run_database_failure():
    """Translate session retrieval failures."""
    db = MagicMock()
    db.runs.find_one.side_effect = PyMongoError("Read failed")

    with pytest.raises(DataStoreError) as error:
        get_run(db, ObjectId(), ObjectId())

    assert isinstance(error.value.__cause__, PyMongoError)


def test_complete_run():
    """Complete an owned active session in one conditional update."""
    db = MagicMock()
    run_id = ObjectId()
    user_id = ObjectId()
    result = sample_result()

    expected = {
        "_id": run_id,
        "user_id": user_id,
        "status": "completed",
        "result": result,
    }

    db.runs.find_one_and_update.return_value = expected

    completed = complete_run(db, run_id, user_id, result)

    assert completed == expected

    db.runs.find_one_and_update.assert_called_once()
    call = db.runs.find_one_and_update.call_args

    assert call.args[0] == {
        "_id": run_id,
        "user_id": user_id,
        "status": "active",
    }

    updates = call.args[1]["$set"]

    assert updates["status"] == "completed"
    assert updates["result"] == result
    assert isinstance(updates["completed_at"], datetime)
    assert call.kwargs["return_document"] == ReturnDocument.AFTER

    db.runs.find_one.assert_not_called()


def test_complete_run_identical_retry():
    """Return the stored result when an identical request is repeated."""
    db = MagicMock()
    run_id = ObjectId()
    user_id = ObjectId()
    result = sample_result()

    existing = {
        "_id": run_id,
        "user_id": user_id,
        "status": "completed",
        "result": result.copy(),
    }

    db.runs.find_one_and_update.return_value = None
    db.runs.find_one.return_value = existing

    completed = complete_run(db, run_id, user_id, result)

    assert completed == existing
    db.runs.find_one_and_update.assert_called_once()
    db.runs.find_one.assert_called_once_with({"_id": run_id, "user_id": user_id})
    db.runs.insert_one.assert_not_called()


@pytest.mark.parametrize(
    "field",
    ["score", "bananas_collected", "xp_awarded"],
)
def test_complete_run_conflicting_retry(field):
    """Reject attempts to change previously accepted results."""
    db = MagicMock()
    run_id = ObjectId()
    user_id = ObjectId()

    original = sample_result()
    changed = original.copy()
    changed[field] += 1

    db.runs.find_one_and_update.return_value = None
    db.runs.find_one.return_value = {
        "_id": run_id,
        "user_id": user_id,
        "status": "completed",
        "result": original,
    }

    with pytest.raises(RunConflictError):
        complete_run(db, run_id, user_id, changed)

    db.runs.find_one_and_update.assert_called_once()
    db.runs.insert_one.assert_not_called()


def test_complete_run_missing_or_unowned():
    """Reject missing sessions and sessions owned by another player."""
    db = MagicMock()
    run_id = ObjectId()
    user_id = ObjectId()

    db.runs.find_one_and_update.return_value = None
    db.runs.find_one.return_value = None

    with pytest.raises(RunNotFoundError):
        complete_run(db, run_id, user_id, sample_result())

    db.runs.find_one.assert_called_once_with({"_id": run_id, "user_id": user_id})


@pytest.mark.parametrize(
    "result",
    [
        None,
        [],
        "invalid",
        {},
        {"score": 100},
        {"score": 100, "bananas_collected": 5},
        {**sample_result(), "extra": 10},
        {**sample_result(), "user_id": ObjectId()},
        {**sample_result(), "status": "completed"},
    ],
)
def test_complete_run_invalid_result_structure(result):
    """Reject missing fields and unsupported result structures."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        complete_run(db, ObjectId(), ObjectId(), result)

    db.runs.find_one_and_update.assert_not_called()


@pytest.mark.parametrize(
    "field",
    ["score", "bananas_collected", "xp_awarded"],
)
@pytest.mark.parametrize(
    "value",
    [-1, True, False, None, "100", 1.5, 2**63],
)
def test_complete_run_invalid_result_values(field, value):
    """Reject unsupported result values before writing."""
    db = MagicMock()
    result = sample_result()
    result[field] = value

    with pytest.raises(InvalidDataError):
        complete_run(db, ObjectId(), ObjectId(), result)

    db.runs.find_one_and_update.assert_not_called()


def test_complete_run_zero_results():
    """Allow completed sessions with no earned rewards."""
    db = MagicMock()
    result = {
        "score": 0,
        "bananas_collected": 0,
        "xp_awarded": 0,
    }

    db.runs.find_one_and_update.return_value = {
        "status": "completed",
        "result": result,
    }

    completed = complete_run(db, ObjectId(), ObjectId(), result)

    assert completed["result"] == result


def test_complete_run_database_failure():
    """Translate database failures during completion."""
    db = MagicMock()
    db.runs.find_one_and_update.side_effect = PyMongoError("Write failed")

    with pytest.raises(DataStoreError) as error:
        complete_run(db, ObjectId(), ObjectId(), sample_result())

    assert isinstance(error.value.__cause__, PyMongoError)


def test_get_game_history():
    """Request completed sessions in descending completion order."""
    db = MagicMock()
    user_id = ObjectId()
    cursor = MagicMock()

    expected = [
        {"result": {"score": 200}},
        {"result": {"score": 100}},
    ]

    db.runs.find.return_value = cursor
    cursor.sort.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.__iter__.return_value = iter(expected)

    history = get_game_history(db, user_id, limit=2)

    assert history == expected

    db.runs.find.assert_called_once()

    query, projection = db.runs.find.call_args.args

    assert query == {"user_id": user_id, "status": "completed"}

    expected_fields = {
        "_id",
        "level_id",
        "rules_version",
        "started_at",
        "completed_at",
        "result",
    }

    assert set(projection) == expected_fields
    assert all(value == 1 for value in projection.values())

    cursor.sort.assert_called_once_with("completed_at", DESCENDING)
    cursor.limit.assert_called_once_with(2)


def test_get_game_history_default_limit():
    """Return at most twenty sessions by default."""
    db = MagicMock()
    cursor = MagicMock()

    db.runs.find.return_value = cursor
    cursor.sort.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.__iter__.return_value = iter([])

    history = get_game_history(db, ObjectId())
    assert isinstance(history, list)
    assert not history
    cursor.limit.assert_called_once_with(20)


@pytest.mark.parametrize("limit", [1, 100])
def test_get_game_history_limit_boundaries(limit):
    """Accept both supported history limit boundaries."""
    db = MagicMock()
    cursor = MagicMock()

    db.runs.find.return_value = cursor
    cursor.sort.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.__iter__.return_value = iter([])

    history = get_game_history(db, ObjectId(), limit)
    assert isinstance(history, list)
    assert not history
    cursor.limit.assert_called_once_with(limit)


@pytest.mark.parametrize(
    "limit",
    [0, -1, 101, None, True, False, "20", 2.5],
)
def test_get_game_history_invalid_limit(limit):
    """Reject invalid history limits before querying MongoDB."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        get_game_history(db, ObjectId(), limit)

    db.runs.find.assert_not_called()


def test_get_game_history_invalid_user():
    """Reject invalid player identifiers."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        get_game_history(db, "invalid")

    db.runs.find.assert_not_called()


def test_get_game_history_database_failure():
    """Translate database failures during history retrieval."""
    db = MagicMock()
    db.runs.find.side_effect = PyMongoError("Read failed")

    with pytest.raises(DataStoreError) as error:
        get_game_history(db, ObjectId())

    assert isinstance(error.value.__cause__, PyMongoError)
