"""Assemble the authenticated Digital Descent API once per worker."""

from collections.abc import Callable
from weakref import finalize

from flask import Flask
from pymongo.database import Database

from . import db
from .auth import AuthConfig, install_auth
from .deadline_store import TURN_DEADLINES, MongoDeadlineStore
from .gameplay_routes import create_gameplay_blueprint
from .session_repository import SessionRepository
from .session_routes import create_session_blueprint


def create_app(
    *,
    current_user_id: Callable[[], str | None] | None = None,
    database: Database | None = None,
) -> Flask:
    """Require a trusted per-request identity. Injected databases remain caller-owned."""
    config = AuthConfig.from_environment() if current_user_id is None else None
    if config is None and not callable(current_user_id):
        raise RuntimeError("A trusted current_user_id provider is required")

    app = Flask(__name__, static_folder=None)
    if database is not None:
        _register(app, database, current_user_id, config)
        return app

    client, database = db.connect()
    # Keep the connection pool across requests. Close on app disposal or exit.
    close = finalize(app, client.close)
    try:
        _register(app, database, current_user_id, config)
    except Exception:
        close()
        raise
    return app


def _register(app, database, current_user_id, config):
    if config is not None:
        current_user_id = install_auth(app, database, config)
    repository = SessionRepository(db.sessions_collection(database))
    deadlines = MongoDeadlineStore(database[TURN_DEADLINES])
    app.register_blueprint(create_session_blueprint(repository, current_user_id))
    app.register_blueprint(
        create_gameplay_blueprint(repository, deadlines, current_user_id)
    )
