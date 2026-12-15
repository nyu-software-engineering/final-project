"""Unit tests for MongoDB index initialization."""

from unittest.mock import MagicMock, call

import pytest
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import OperationFailure

from data.errors import DataStoreError
from data.indexes import ensure_indexes


def test_user_indexes():
    """Verify unique username and email indexes."""
    database = MagicMock()

    ensure_indexes(database)

    expected_calls = [
        call(
            [("username_normalized", ASCENDING)],
            unique=True,
            name="unique_username",
        ),
        call(
            [("email_normalized", ASCENDING)],
            unique=True,
            name="unique_email",
        ),
    ]

    assert database.users.create_index.call_args_list == expected_calls


def test_run_index():
    """Verify the compound game history index."""
    database = MagicMock()

    ensure_indexes(database)

    database.runs.create_index.assert_called_once_with(
        [
            ("user_id", ASCENDING),
            ("status", ASCENDING),
            ("completed_at", DESCENDING),
        ],
        name="user_completed_runs",
    )


def test_index_initialization_failure():
    """Convert MongoDB index failures into application errors."""
    database = MagicMock()

    database.users.create_index.side_effect = OperationFailure("Index creation failed")

    with pytest.raises(DataStoreError):
        ensure_indexes(database)
