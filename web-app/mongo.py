"""Connect the Flask application to the shared MongoDB data layer."""

from threading import Lock
from weakref import finalize

from flask import current_app
from pymongo.errors import PyMongoError

from data import database
from data.errors import (
    DataStoreError,
    DuplicateUserError,
    InvalidDataError,
    UserNotFoundError,
)
from data.indexes import ensure_indexes


class MongoStore:
    """Share a single connection pool across requests to one Flask app."""

    def __init__(self):
        self._lock = Lock()
        self._db = None

    def get_db(self):
        """Publish the database only after all required indexes are ready."""
        with self._lock:
            if self._db is None:
                client = database.create_client()
                try:
                    db = database.get_database(client)
                    ensure_indexes(db)
                except Exception:
                    database.close_client(client)
                    raise
                finalize(self, database.close_client, client)
                self._db = db
            return self._db


def get_db():
    """Return the database for the active Flask application."""
    return current_app.extensions["mongo"].get_db()


def init_app(app):
    """Register lazy database access and public error responses."""
    app.extensions["mongo"] = MongoStore()

    @app.get("/ready")
    def ready():
        get_db().command("ping")
        return {"status": "ok"}

    @app.errorhandler(InvalidDataError)
    def invalid_data(_error):
        return {"error": "Invalid data."}, 400

    @app.errorhandler(DuplicateUserError)
    def duplicate_user(_error):
        return {"error": "Account already exists."}, 409

    @app.errorhandler(UserNotFoundError)
    def missing_user(_error):
        return {"error": "User not found."}, 404

    @app.errorhandler(DataStoreError)
    @app.errorhandler(PyMongoError)
    def unavailable(error):
        app.logger.error("Database operation failed (%s)", type(error).__name__)
        return {"error": "Database unavailable."}, 503
