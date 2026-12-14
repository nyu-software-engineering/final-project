"""Tests for MongoDB connection and initialization."""

from unittest.mock import patch

import mongomock
import pytest
from pymongo.errors import DuplicateKeyError

from app import create_app
from app.db import get_db


@pytest.fixture(name="database_app")
def fixture_database_app():
    """Create an isolated Flask application for database testing."""
    return create_app(
        {
            "TESTING": True,
            "MONGO_URI": "mongodb://localhost:27017",
            "MONGO_DBNAME": "test_popcorn",
        }
    )


def test_database_connection(database_app):
    """Test that get_db creates a MongoDB client."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db = get_db()

            assert db is not None
            assert db.name == "test_popcorn"
            assert "mongo_client" in database_app.extensions


def test_database_reuse(database_app):
    """Test that multiple calls reuse the same MongoDB client."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db1 = get_db()
            db2 = get_db()

            assert db1.client is db2.client
            assert database_app.extensions["mongo_ready"] is True


def test_indexes_created(database_app):
    """Test that all required database indexes are created."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db = get_db()

            assert "username_key_1" in db.accounts.index_information()
            assert "expires_at_1" in db.tokens.index_information()
            assert "imdb_id_1" in db.movies.index_information()
            assert "join_code_1" in db.sessions.index_information()
            assert "participants.account_id_1" in db.sessions.index_information()
            assert "account_id_1_movie_id_1" in db.history.index_information()


def test_duplicate_username(database_app):
    """Test that duplicate usernames are rejected."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db = get_db()

            db.accounts.insert_one({"username_key": "yufei"})

            with pytest.raises(DuplicateKeyError):
                db.accounts.insert_one({"username_key": "yufei"})


def test_duplicate_movie(database_app):
    """Test that duplicate IMDb IDs are rejected."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db = get_db()

            db.movies.insert_one({"imdb_id": "tt1375666"})

            with pytest.raises(DuplicateKeyError):
                db.movies.insert_one({"imdb_id": "tt1375666"})


def test_duplicate_join_code(database_app):
    """Test that duplicate multiplayer join codes are rejected."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db = get_db()

            db.sessions.insert_one({"join_code": "ABC123"})

            with pytest.raises(DuplicateKeyError):
                db.sessions.insert_one({"join_code": "ABC123"})


def test_duplicate_history(database_app):
    """Test that a user cannot have duplicate movie history records."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db = get_db()

            db.history.insert_one(
                {"account_id": "user1", "movie_id": "movie1"}
            )

            with pytest.raises(DuplicateKeyError):
                db.history.insert_one(
                    {"account_id": "user1", "movie_id": "movie1"}
                )


def test_token_expiration_index(database_app):
    """Test that the token expiration index is configured correctly."""
    with database_app.app_context():
        with patch("app.db.MongoClient", mongomock.MongoClient):
            db = get_db()

            indexes = db.tokens.index_information()

            assert indexes["expires_at_1"]["expireAfterSeconds"] == 0
            