"""Calls from the frontend to the backend API.

Pages should only talk to the backend through the functions in this file,
so the backend can change without touching the pages.
"""

import requests
from flask import current_app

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
