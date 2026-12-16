"""Assemble the authenticated Digital Descent API once per worker."""

import os
from collections.abc import Callable, Mapping
from weakref import finalize

from flask import Flask, jsonify
from pymongo.database import Database
from pymongo.errors import PyMongoError

from . import db
from .auth import AuthConfig, install_auth
from .deadline_store import TURN_DEADLINES, MongoDeadlineStore
from .gameplay_routes import create_gameplay_blueprint
from .session_repository import SessionRepository
from .session_routes import create_session_blueprint

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5001


def create_app(
    database: Database | None = None,
    current_user_id: Callable[[], str | None] | None = None,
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
    app.extensions["session_repository"] = repository
    deadlines = MongoDeadlineStore(database[TURN_DEADLINES])
    app.register_blueprint(create_session_blueprint(repository, current_user_id))
    app.register_blueprint(
        create_gameplay_blueprint(repository, deadlines, current_user_id)
    )

    @app.get("/health")
    def health():
        """Report whether MongoDB answers, for container and deploy checks."""
        try:
            healthy = db.ping(database.client)
        except PyMongoError:
            healthy = False
        if healthy:
            return jsonify(status="ok"), 200
        return jsonify(status="database unavailable"), 503


def address(environ: Mapping[str, str] | None = None) -> tuple[str, int]:
    """Read the listening host and port. Containers set HOST=0.0.0.0."""
    env = os.environ if environ is None else environ
    host = env.get("HOST", "").strip() or DEFAULT_HOST
    port = int(env.get("PORT", "").strip() or DEFAULT_PORT)
    return host, port


def main() -> None:
    """Start Flask's development server. Production needs a WSGI server."""
    host, port = address()
    create_app().run(host=host, port=port)


if __name__ == "__main__":
    main()
