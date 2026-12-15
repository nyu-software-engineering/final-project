"""Who is signed in, stored in Flask's signed session cookie.

The login page should call ``sign_in(token, username)`` with the token from
the backend's ``/auth/login`` or ``/auth/register`` response, and the logout
route should call ``sign_out()``. Everything else reads the state from here.
"""

from functools import wraps

from flask import redirect, request, session

TOKEN_KEY = "token"
USERNAME_KEY = "username"
LOGIN_URL = "/login"


def sign_in(token, username):
    """Remember the signed-in user for later requests."""
    session[TOKEN_KEY] = token
    session[USERNAME_KEY] = username


def sign_out():
    """Forget the signed-in user."""
    session.pop(TOKEN_KEY, None)
    session.pop(USERNAME_KEY, None)


def get_token():
    """Return the backend token, or None for guests."""
    return session.get(TOKEN_KEY)


def get_username():
    """Return the signed-in username, or None for guests."""
    return session.get(USERNAME_KEY)


def login_redirect():
    """Send the user to the login page, coming back here afterwards."""
    return redirect(f"{LOGIN_URL}?next={request.path}")


def login_required(view):
    """Redirect guests to the login page before running ``view``."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if get_token() is None:
            return login_redirect()
        return view(*args, **kwargs)

    return wrapper
