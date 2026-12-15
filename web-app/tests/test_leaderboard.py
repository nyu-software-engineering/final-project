"""Unit tests for leaderboard aggregation and ranking."""

from unittest.mock import MagicMock

import pytest
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from data.errors import DataStoreError, InvalidDataError
from data.leaderboard import get_leaderboard


def leaderboard_pipeline(limit=20):
    """Capture the aggregation pipeline for inspection."""
    db = MagicMock()
    db.runs.aggregate.return_value = iter([])

    get_leaderboard(db, limit)

    db.runs.aggregate.assert_called_once()

    return db.runs.aggregate.call_args.args[0]


def test_get_leaderboard():
    """Return ranked players from the aggregation result."""
    db = MagicMock()

    expected = [
        {"username": "Abel", "personal_best": 950},
        {"username": "Biniam", "personal_best": 850},
        {"username": "Rayyan", "personal_best": 750},
    ]

    db.runs.aggregate.return_value = iter(expected)

    leaderboard = get_leaderboard(db)

    assert leaderboard == expected
    assert len(leaderboard) == 3
    db.runs.aggregate.assert_called_once()


def test_empty_leaderboard():
    """Return an empty list when no completed games exist."""
    db = MagicMock()
    db.runs.aggregate.return_value = iter([])

    leaderboard = get_leaderboard(db)

    assert isinstance(leaderboard, list)
    assert not leaderboard


def test_leaderboard_pipeline_order():
    """Apply aggregation operations in the intended order."""
    pipeline = leaderboard_pipeline()

    stages = [next(iter(stage)) for stage in pipeline]

    assert stages == [
        "$match",
        "$group",
        "$lookup",
        "$unwind",
        "$sort",
        "$limit",
        "$project",
    ]


def test_leaderboard_completed_games_only():
    """Exclude active game sessions from ranking calculations."""
    pipeline = leaderboard_pipeline()

    assert pipeline[0]["$match"] == {"status": "completed"}


def test_leaderboard_groups_by_player():
    """Group completed games by player rather than individual runs."""
    pipeline = leaderboard_pipeline()
    group = pipeline[1]["$group"]

    assert group["_id"] == "$user_id"


def test_leaderboard_uses_highest_score():
    """Select the highest completed score for each player."""
    pipeline = leaderboard_pipeline()
    group = pipeline[1]["$group"]

    assert group["personal_best"] == {"$max": "$result.score"}


def test_leaderboard_account_lookup():
    """Join aggregated results with their corresponding accounts."""
    pipeline = leaderboard_pipeline()
    lookup = pipeline[2]["$lookup"]

    assert lookup["from"] == "users"
    assert lookup["localField"] == "_id"
    assert lookup["foreignField"] == "_id"
    assert lookup["as"] == "player"


def test_leaderboard_excludes_missing_accounts():
    """Use unwind without preserving unmatched player records."""
    pipeline = leaderboard_pipeline()

    assert pipeline[3]["$unwind"] == "$player"


def test_leaderboard_score_order():
    """Rank higher personal best scores before lower scores."""
    pipeline = leaderboard_pipeline()
    sorting = pipeline[4]["$sort"]

    assert next(iter(sorting)) == "personal_best"
    assert sorting["personal_best"] == DESCENDING


def test_leaderboard_tie_breaking():
    """Resolve equal scores consistently using username and identifier."""
    pipeline = leaderboard_pipeline()
    sorting = pipeline[4]["$sort"]

    assert list(sorting.items()) == [
        ("personal_best", DESCENDING),
        ("player.username_normalized", ASCENDING),
        ("_id", ASCENDING),
    ]


def test_leaderboard_public_fields_only():
    """Restrict leaderboard output to public player information."""
    pipeline = leaderboard_pipeline()
    projection = pipeline[-1]["$project"]

    assert projection["_id"] == 0
    assert projection["username"] == "$player.username"
    assert projection["personal_best"] == 1

    assert set(projection) == {
        "_id",
        "username",
        "personal_best",
    }


def test_leaderboard_default_limit():
    """Restrict leaderboard results to twenty players by default."""
    db = MagicMock()
    db.runs.aggregate.return_value = iter([])

    get_leaderboard(db)

    pipeline = db.runs.aggregate.call_args.args[0]

    assert pipeline[5]["$limit"] == 20


@pytest.mark.parametrize("limit", [1, 5, 10, 20, 50, 100])
def test_leaderboard_valid_limits(limit):
    """Accept supported leaderboard sizes."""
    pipeline = leaderboard_pipeline(limit)

    assert pipeline[5]["$limit"] == limit


@pytest.mark.parametrize(
    "limit",
    [
        0,
        -1,
        101,
        1000,
        None,
        True,
        False,
        "10",
        2.5,
        [],
        {},
    ],
)
def test_leaderboard_invalid_limits(limit):
    """Reject invalid limits before accessing the database."""
    db = MagicMock()

    with pytest.raises(InvalidDataError):
        get_leaderboard(db, limit)

    db.runs.aggregate.assert_not_called()


def test_leaderboard_database_failure():
    """Translate aggregation failures into application errors."""
    db = MagicMock()
    db.runs.aggregate.side_effect = PyMongoError("Database unavailable")

    with pytest.raises(DataStoreError) as error:
        get_leaderboard(db)

    assert isinstance(error.value.__cause__, PyMongoError)
    db.runs.aggregate.assert_called_once()


def test_leaderboard_cursor_failure():
    """Handle database errors while retrieving aggregation results."""
    db = MagicMock()

    def failing_cursor():
        yield {"username": "Player", "personal_best": 100}
        raise PyMongoError("Cursor interrupted")

    db.runs.aggregate.return_value = failing_cursor()

    with pytest.raises(DataStoreError) as error:
        get_leaderboard(db)

    assert isinstance(error.value.__cause__, PyMongoError)
