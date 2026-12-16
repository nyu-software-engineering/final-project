"""Run the game sessions API as its own service, separate from the frontend."""

import os
from collections.abc import Callable, Mapping

from flask import Flask, jsonify
from pymongo.errors import PyMongoError

from . import db
from .session_repository import SessionRepository
from .session_routes import create_session_blueprint

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5001


def signed_out() -> None:
    """Treat every request as signed out until the auth subsystem exists.

    Session routes return 401 with this provider. Never replace it with an
    identity read from request fields or client-supplied headers.
    """
    return None


def create_app(
    database=None, current_user_id: Callable[[], str | None] = signed_out
) -> Flask:
    """Build the API. Connect from the environment unless a database is given."""
    if database is None:
        _, database = db.connect()
    repository = SessionRepository(db.sessions_collection(database))

    app = Flask(__name__)
    app.extensions["session_repository"] = repository
    app.register_blueprint(create_session_blueprint(repository, current_user_id))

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

    return app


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
