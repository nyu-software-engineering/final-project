"""Same-origin authentication for the session and gameplay blueprints."""

import hmac
import os
from dataclasses import dataclass
from urllib.parse import urlsplit

from flask import Blueprint, g, jsonify, request
from pymongo.errors import PyMongoError

from .accounts import Accounts, credentials
from .auth_sessions import ABSOLUTE, AuthSessions


@dataclass(frozen=True, repr=False)
class AuthConfig:
    """Validate server settings before connecting to MongoDB."""

    origin: str
    key: bytes

    @classmethod
    def from_environment(cls):
        """Allow plain HTTP only for explicit local development on loopback."""
        origin = os.environ.get("PUBLIC_ORIGIN", "")
        key = os.environ.get("AUTH_SESSION_KEY", "").encode()
        parsed = urlsplit(origin)
        local = (
            os.environ.get("AUTH_LOCAL_DEV") == "1"
            and parsed.hostname in {"localhost", "127.0.0.1"}
            and parsed.scheme == "http"
        )
        if (
            len(key) < 32
            or not parsed.hostname
            or parsed.username is not None
            or origin != f"{parsed.scheme}://{parsed.netloc}"
            or not (local or parsed.scheme == "https")
        ):
            raise RuntimeError(
                "Configure PUBLIC_ORIGIN and AUTH_SESSION_KEY for current_user_id"
            )
        return cls(origin, key)


def current_user_id():
    """Return identity only from the verified server record for this request."""
    return g.auth_record["user_id"] if g.auth_record else None


def install_auth(app, database, config):
    """Install the cookie guard before the API blueprints."""

    sessions = AuthSessions(database, config.key)
    accounts = Accounts(database)
    secure = config.origin.startswith("https://")
    cookie = "__Host-dd_session" if secure else "dd_local_session"
    routes = Blueprint("auth", __name__, url_prefix="/api/auth")
    app.config["MAX_CONTENT_LENGTH"] = 16384

    _protect_responses(app)

    @app.before_request
    def guard():
        origin = request.headers.get("Origin")
        if origin and origin != config.origin:
            return jsonify(error="Origin rejected"), 403
        token = request.cookies.get(cookie)
        g.auth_record = sessions.lookup(token) if token else None
        g.csrf = sessions.digest("csrf", token) if g.auth_record else None
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            if request.blueprint != "auth" and not current_user_id():
                return jsonify(error="Authentication required"), 401
            supplied = request.headers.get("X-CSRF-Token", "")
            if (
                origin != config.origin
                or not g.csrf
                or not supplied.isascii()
                or not hmac.compare_digest(g.csrf, supplied)
            ):
                return jsonify(error="Invalid request verification"), 403
        if g.auth_record and not sessions.touch(g.auth_record):
            return jsonify(error="Session expired"), 401
        return None

    def issue(player=None, status=200):
        token = sessions.issue(player)
        response = jsonify(username=player, csrf_token=sessions.digest("csrf", token))
        response.status_code = status
        response.set_cookie(
            cookie,
            token,
            secure=secure,
            httponly=True,
            samesite="Lax",
            path="/",
            max_age=int(ABSOLUTE.total_seconds()),
        )
        return response

    @routes.get("/session")
    def session_status():
        if g.auth_record:
            return jsonify(username=current_user_id(), csrf_token=g.csrf)
        if not sessions.within_limit("bootstrap", request.remote_addr, 120):
            return jsonify(error="Try again later"), 429
        return issue()

    @routes.post("/login")
    @routes.post("/register")
    def sign_in():
        if current_user_id():
            return jsonify(error="Already signed in"), 409
        fields = credentials(request.get_json(silent=True))
        if not fields or request.args:
            return jsonify(error="Invalid account details"), 400
        name, password = fields
        if not sessions.within_limit(
            "source", request.remote_addr, 60
        ) or not sessions.within_limit("name", name, 10):
            return jsonify(error="Try again later"), 429
        register = request.path.endswith("/register")
        verify = accounts.register if register else accounts.verify
        if not verify(name, password):
            return jsonify(error="Unable to sign in or register"), 401
        if not sessions.revoke(g.auth_record):
            return jsonify(error="Session expired"), 401
        return issue(name, 201 if register else 200)

    @routes.post("/logout")
    def logout():
        sessions.revoke(g.auth_record)
        response = app.response_class(status=204)
        response.delete_cookie(
            cookie, secure=secure, httponly=True, samesite="Lax", path="/"
        )
        return response

    app.register_blueprint(routes)
    return current_user_id


def _protect_responses(app):
    @app.errorhandler(PyMongoError)
    def unavailable(_error):
        return jsonify(error="Service unavailable"), 503

    @app.after_request
    def private(response):
        response.headers["Cache-Control"] = "private, no-store"
        return response
