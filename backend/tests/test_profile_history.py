"""Tests for watched/seen movie history."""

from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId

from app.db import get_db
from app.profile import history

ACCOUNT = ObjectId()
OTHER = ObjectId()


def test_mark_watched_creates_record(app):
    """Marking a movie watched stores one watched record."""
    with app.app_context():
        history.mark_watched(ACCOUNT, 348)
        record = get_db().history.find_one({"account_id": ACCOUNT})

    assert record["movie_id"] == 348
    assert record["status"] == history.WATCHED
    assert "updated_at" in record


def test_mark_watched_accepts_string_ids(app):
    """Account ids from current_account() are strings; both forms work."""
    with app.app_context():
        history.mark_watched(str(ACCOUNT), "348")
        assert history.watched_ids(ACCOUNT) == [348]


def test_mark_watched_twice_keeps_one_record(app):
    """Watching the same movie again doesn't duplicate it."""
    with app.app_context():
        history.mark_watched(ACCOUNT, 348)
        history.mark_watched(ACCOUNT, 348)
        assert get_db().history.count_documents({"account_id": ACCOUNT}) == 1


def test_invalid_account_id_raises(app):
    """Garbage account ids fail clearly instead of matching nothing."""
    with app.app_context(), pytest.raises(ValueError, match="Invalid account id"):
        history.mark_watched("not-an-id", 348)


def test_unmark_watched(app):
    """Unmarking removes the record; unmarking again reports nothing removed."""
    with app.app_context():
        history.mark_watched(ACCOUNT, 348)
        assert history.unmark_watched(ACCOUNT, 348) is True
        assert history.unmark_watched(ACCOUNT, 348) is False
        assert not history.watched_ids(ACCOUNT)


def test_unmark_watched_ignores_seen_movies(app):
    """A movie that was only seen can't be 'unwatched'."""
    with app.app_context():
        history.mark_seen(ACCOUNT, [348])
        assert history.unmark_watched(ACCOUNT, 348) is False
        assert get_db().history.count_documents({}) == 1


def test_mark_seen_does_not_downgrade_watched(app):
    """Being shown a watched movie again keeps it watched."""
    with app.app_context():
        history.mark_watched(ACCOUNT, 348)
        history.mark_seen(ACCOUNT, [348, 999])

        statuses = {
            record["movie_id"]: record["status"]
            for record in get_db().history.find({"account_id": ACCOUNT})
        }
    assert statuses == {348: history.WATCHED, 999: history.SEEN}


def test_mark_watched_upgrades_seen(app):
    """Watching a movie that was only seen marks it watched."""
    with app.app_context():
        history.mark_seen(ACCOUNT, [348])
        history.mark_watched(ACCOUNT, 348)
        assert history.watched_ids(ACCOUNT) == [348]


def test_watched_ids_newest_first_and_per_account(app):
    """Watched ids are ordered newest first and limited to the account."""
    with app.app_context():
        for movie_id in (1, 2, 3):
            history.mark_watched(ACCOUNT, movie_id)
        history.mark_watched(OTHER, 99)
        base = datetime.now(UTC)
        for offset, movie_id in enumerate((1, 2, 3)):
            get_db().history.update_one(
                {"account_id": ACCOUNT, "movie_id": movie_id},
                {"$set": {"updated_at": base + timedelta(minutes=offset)}},
            )

        assert history.watched_ids(ACCOUNT) == [3, 2, 1]


def test_get_excluded_ids(app):
    """Watched movies are always excluded; seen ones only when asked."""
    with app.app_context():
        history.mark_watched(ACCOUNT, 1)
        history.mark_seen(ACCOUNT, [2])
        history.mark_watched(OTHER, 3)

        assert history.get_excluded_ids(ACCOUNT) == [1]
        assert sorted(history.get_excluded_ids(ACCOUNT, include_seen=True)) == [1, 2]


def test_get_excluded_ids_for_guest(app):
    """Guests without an account exclude nothing."""
    with app.app_context():
        assert not history.get_excluded_ids(None)
