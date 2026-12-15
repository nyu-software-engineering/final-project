"""Calls from the frontend to the backend API.

Pages should only talk to the backend through the functions in this file,
so the backend can change without touching the pages.
"""

import requests
from flask import current_app

from . import auth_state

TIMEOUT_SECONDS = 5


class BackendError(Exception):
    """The backend could not be reached or returned an error."""


def _get(path):
    """GET a backend path like ``/movies/genres`` and return its JSON body."""
    url = f"{current_app.config['BACKEND_URL']}{path}"
    try:
        response = requests.get(url, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as error:
        raise BackendError(str(error)) from error
    return response.json()


def get_genres():
    """Return genres from Seth's backend route, e.g. ``[{"id": 28, "name": "Action"}]``."""
    return _get("/movies/genres")["genres"]


class NotSignedIn(BackendError):
    """The user has no valid login token (missing or expired)."""


def _request(method, path, json=None):
    """Send an authenticated request to the backend.

    Adds the signed-in user's bearer token, returns the JSON body (or None
    for empty responses), and signs the user out if the token is rejected.
    """
    token = auth_state.get_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    url = f"{current_app.config['BACKEND_URL']}{path}"
    try:
        response = requests.request(
            method, url, json=json, headers=headers, timeout=TIMEOUT_SECONDS
        )
    except requests.RequestException as error:
        raise BackendError(str(error)) from error

    if response.status_code == 401:
        auth_state.sign_out()
        raise NotSignedIn("Sign in required")
    if response.status_code >= 400:
        raise BackendError(f"Backend returned HTTP {response.status_code}")
    if response.status_code == 204 or not response.content:
        return None
    return response.json()


def get_profile():
    """Return ``{"account", "watched", "watched_count"}`` for the signed-in user."""
    return _request("GET", "/profile")


def add_watched(tmdb_id):
    """Mark a movie as watched for the signed-in user."""
    return _request("POST", f"/profile/watched/{int(tmdb_id)}")


def remove_watched(tmdb_id):
    """Remove a movie from the signed-in user's watched list."""
    _request("DELETE", f"/profile/watched/{int(tmdb_id)}")
