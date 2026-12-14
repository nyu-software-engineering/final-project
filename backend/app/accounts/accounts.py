"""Account registration, login, logout, and authentication."""

import re
import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from flask import Blueprint, request
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db

bp = Blueprint("auth", __name__, url_prefix="/auth")


def _credentials():
    """Validate the username and password from the request."""
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return None

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return None

    # Username must contain 3-32 letters, numbers, or underscores
    if not re.fullmatch(r"[a-zA-Z0-9_]{3,32}", username):
        return None

    # Password must contain 8-128 characters
    if not 8 <= len(password) <= 128:
        return None

    return username, password


def _public(account):
    """Return account information without exposing the password hash."""
    return {
        "id": str(account["_id"]),
        "username": account["username"],
    }


def _digest(token):
    """Hash a token before storing it in MongoDB."""
    return sha256(token.encode()).hexdigest()


def _issue(account):
    """Generate a login token that expires after seven days."""
    db = get_db()
    token = secrets.token_urlsafe(32)

    db.tokens.insert_one(
        {
            "_id": _digest(token),
            "account_id": account["_id"],
            "expires_at": datetime.now(UTC) + timedelta(days=7),
        }
    )

    return {
        "account": _public(account),
        "token": token,
    }, {"Cache-Control": "no-store"}


@bp.post("/register")
def register():
    """Create a new account and automatically log the user in."""
    credentials = _credentials()

    if not credentials:
        return {
            "error": (
                "Username must be 3-32 letters, numbers, or underscores. "
                "Password must be 8-128 characters."
            )
        }, 400

    username, password = credentials
    db = get_db()

    account = {
        "username": username,
        "username_key": username.lower(),
        "password_hash": generate_password_hash(password),
        "created_at": datetime.now(UTC),
    }

    # Prevent duplicate usernames
    try:
        db.accounts.insert_one(account)
    except DuplicateKeyError:
        return {"error": "Username already taken"}, 409

    body, headers = _issue(account)
    return body, 201, headers


@bp.post("/login")
def login():
    """Authenticate an existing user."""
    credentials = _credentials()

    if not credentials:
        return {"error": "Invalid username or password"}, 401

    username, password = credentials
    db = get_db()

    # Look up the username without case sensitivity
    account = db.accounts.find_one(
        {"username_key": username.lower()}
    )

    # Verify the password against the stored hash
    if not account or not check_password_hash(
        account["password_hash"], password
    ):
        return {"error": "Invalid username or password"}, 401

    return _issue(account)


def _token_id():
    """Extract and hash the bearer token from the request."""
    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")

    if scheme.lower() == "bearer" and token:
        return _digest(token)

    return None


def current_account():
    """Return the currently authenticated account, or None."""
    token_id = _token_id()

    if not token_id:
        return None

    db = get_db()

    # Check that the token exists and has not expired
    token = db.tokens.find_one(
        {
            "_id": token_id,
            "expires_at": {"$gt": datetime.now(UTC)},
        }
    )

    if not token:
        return None

    account = db.accounts.find_one(
        {"_id": token["account_id"]}
    )

    if not account:
        return None

    return _public(account)


@bp.get("/me")
def me():
    """Return the currently logged-in user's information."""
    account = current_account()

    if not account:
        return {"error": "Sign in required"}, 401

    return account, 200


@bp.post("/logout")
def logout():
    """Log out the user by deleting their current token."""
    token_id = _token_id()

    if token_id:
        db = get_db()
        db.tokens.delete_one({"_id": token_id})

    return "", 204