"""Account registration for Monkey Mayhem."""

import re
import secrets

from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from data.errors import DataStoreError, DuplicateUserError
from data.users import create_user
from mongo import get_db

auth = Blueprint("auth", __name__)


def registration_error(username, email, password):
    """Validate form fields before opening a connection or hashing a password."""
    if not re.fullmatch(r"[\w-]{3,30}", username):
        return "Use 3–30 letters, numbers, underscores or hyphens for your username."
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email):
        return "Enter a valid email address."
    if not 8 <= len(password) <= 128 or not password.strip():
        return "Use 8–128 characters for your password, including a non-space character."
    return None


@auth.route("/register", methods=["GET", "POST"])
def register():
    """Create an account without signing the player in."""
    if request.method == "GET":
        if session.pop("registration_complete", False):
            return render_template("register.html", registered=True)
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return render_template("register.html", csrf_token=session["csrf_token"])

    token = session.get("csrf_token")
    submitted = request.form.get("csrf_token", "")
    if not token or not secrets.compare_digest(token.encode(), submitted.encode()):
        return "Invalid or expired form. Reload the registration page.", 400

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    def form_error(message, status):
        return render_template(
            "register.html", csrf_token=token, username=username, email=email, error=message
        ), status

    error = registration_error(username, email, password)
    if error:
        return form_error(error, 400)

    try:
        create_user(get_db(), username, email, generate_password_hash(password))
    except DuplicateUserError:
        return form_error("Username or email already in use.", 409)
    except DataStoreError:
        return form_error("Registration is unavailable. Please try again later.", 503)

    session.pop("csrf_token")
    session["registration_complete"] = True
    return redirect(url_for("auth.register"), code=303)
