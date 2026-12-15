"""Unit tests for player progress and account existence verification."""

from unittest.mock import MagicMock

import pytest
from bson import ObjectId
from pymongo.errors import PyMongoError

from data.errors import DataStoreError, InvalidDataError, UserNotFoundError
from data.progress import get_player_progress
from data.users import require_user_exists


def test_require_user_exists():
    """Verify an existing player using only the account identifier."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}

    require_user_exists(db, user_id)

    db.users.find_one.assert_called_once_with(
        {"_id": user_id},
        {"_id": 1},
    )


def test_require_user_missing():
    """Raise an error when the requested player does not exist."""
    db = MagicMock()
    db.users.find_one.return_value = None

    with pytest.raises(UserNotFoundError):
        require_user_exists(db, ObjectId())


def test_require_user_database_failure():
    """Translate account verification failures into application errors."""
    db = MagicMock()
    db.users.find_one.side_effect = PyMongoError("Connection failed")

    with pytest.raises(DataStoreError) as error:
        require_user_exists(db, ObjectId())

    assert isinstance(error.value.__cause__, PyMongoError)


def test_get_player_progress():
    """Return aggregated statistics for an existing player."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}

    expected = {
        "games_played": 5,
        "total_bananas": 120,
        "total_xp": 500,
        "personal_best": 850,
    }

    db.runs.aggregate.return_value = iter([expected])

    progress = get_player_progress(db, user_id)

    assert progress == expected
    db.runs.aggregate.assert_called_once()


def test_progress_filters_completed_player_runs():
    """Restrict aggregation to completed games owned by the player."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}
    db.runs.aggregate.return_value = iter([])

    get_player_progress(db, user_id)

    pipeline = db.runs.aggregate.call_args.args[0]

    assert pipeline[0]["$match"] == {
        "user_id": user_id,
        "status": "completed",
    }


def test_progress_aggregation_operations():
    """Verify the aggregation operators used for each statistic."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}
    db.runs.aggregate.return_value = iter([])

    get_player_progress(db, user_id)

    pipeline = db.runs.aggregate.call_args.args[0]
    group = pipeline[1]["$group"]

    assert group["_id"] is None
    assert group["games_played"] == {"$sum": 1}
    assert group["total_bananas"] == {"$sum": "$result.bananas_collected"}
    assert group["total_xp"] == {"$sum": "$result.xp_awarded"}
    assert group["personal_best"] == {"$max": "$result.score"}


def test_progress_projection():
    """Only return the player statistics defined in the data contract."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}
    db.runs.aggregate.return_value = iter([])

    get_player_progress(db, user_id)

    pipeline = db.runs.aggregate.call_args.args[0]
    projection = pipeline[-1]["$project"]

    expected_fields = {
        "games_played",
        "total_bananas",
        "total_xp",
        "personal_best",
    }

    assert projection["_id"] == 0
    assert set(projection) == expected_fields | {"_id"}
    assert all(projection[field] == 1 for field in expected_fields)


def test_progress_without_completed_games():
    """Return empty totals for an existing player with no completed games."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}
    db.runs.aggregate.return_value = iter([])

    progress = get_player_progress(db, user_id)

    assert progress["games_played"] == 0
    assert progress["total_bananas"] == 0
    assert progress["total_xp"] == 0
    assert progress["personal_best"] is None


def test_progress_zero_personal_best():
    """Preserve a legitimate personal best of zero."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}

    statistics = {
        "games_played": 1,
        "total_bananas": 0,
        "total_xp": 0,
        "personal_best": 0,
    }

    db.runs.aggregate.return_value = iter([statistics])

    progress = get_player_progress(db, user_id)

    assert progress["games_played"] == 1
    assert progress["personal_best"] == 0
    assert progress["personal_best"] is not None


def test_progress_missing_player():
    """Reject progress requests for nonexistent accounts."""
    db = MagicMock()
    db.users.find_one.return_value = None

    with pytest.raises(UserNotFoundError):
        get_player_progress(db, ObjectId())

    db.runs.aggregate.assert_not_called()


@pytest.mark.parametrize(
    "user_id",
    [None, "", "invalid", 123, True, [], {}],
)
def test_progress_invalid_identifier(user_id):
    """Reject invalid player identifiers before accessing MongoDB."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        get_player_progress(db, user_id)

    db.users.find_one.assert_not_called()
    db.runs.aggregate.assert_not_called()


def test_progress_account_lookup_failure():
    """Stop aggregation when account verification fails."""
    db = MagicMock()
    db.users.find_one.side_effect = PyMongoError("Database unavailable")

    with pytest.raises(DataStoreError) as error:
        get_player_progress(db, ObjectId())

    assert isinstance(error.value.__cause__, PyMongoError)
    db.runs.aggregate.assert_not_called()


def test_progress_aggregation_failure():
    """Translate aggregation failures into application errors."""
    db = MagicMock()
    user_id = ObjectId()
    db.users.find_one.return_value = {"_id": user_id}
    db.runs.aggregate.side_effect = PyMongoError("Aggregation failed")

    with pytest.raises(DataStoreError) as error:
        get_player_progress(db, user_id)

    assert isinstance(error.value.__cause__, PyMongoError)
    db.runs.aggregate.assert_called_once()
