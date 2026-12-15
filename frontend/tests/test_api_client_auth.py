"""Tests for authenticated backend requests."""

from unittest.mock import Mock

import pytest
import requests

from app import api_client, auth_state


def fake_response(status_code=200, body=None):
    """Build a fake requests.Response."""
    response = Mock()
    response.status_code = status_code
    response.content = b"" if body is None else b"{}"
    response.json.return_value = body
    return response


@pytest.fixture(name="backend")
def fixture_backend(monkeypatch):
    """Replace requests.request with a mock; set its return_value per test."""
    fake = Mock(return_value=fake_response(200, {}))
    monkeypatch.setattr(requests, "request", fake)
    return fake


def test_request_sends_token_when_signed_in(app, backend):
    """The bearer token is attached for signed-in users."""
    backend.return_value = fake_response(200, {"ok": True})
    with app.test_request_context():
        auth_state.sign_in("tok", "movie_fan")
        assert api_client.get_profile() == {"ok": True}

    args, kwargs = backend.call_args
    assert args == ("GET", f"{app.config['BACKEND_URL']}/profile")
    assert kwargs["headers"] == {"Authorization": "Bearer tok"}


def test_request_without_token_sends_no_header(app, backend):
    """Guests send no Authorization header."""
    with app.test_request_context():
        api_client.get_profile()

    assert backend.call_args.kwargs["headers"] == {}


def test_401_signs_out_and_raises(app, backend):
    """A rejected token signs the user out."""
    backend.return_value = fake_response(401, {"error": "Sign in required"})
    with app.test_request_context():
        auth_state.sign_in("expired", "movie_fan")
        with pytest.raises(api_client.NotSignedIn):
            api_client.get_profile()
        assert auth_state.get_token() is None


def test_http_error_raises_backend_error(app, backend):
    """Other error statuses become BackendError."""
    backend.return_value = fake_response(500, {"error": "boom"})
    with app.test_request_context(), pytest.raises(api_client.BackendError):
        api_client.get_profile()


def test_network_error_raises_backend_error(app, backend):
    """Connection failures become BackendError."""
    backend.side_effect = requests.ConnectionError("down")
    with app.test_request_context(), pytest.raises(api_client.BackendError):
        api_client.get_profile()


def test_add_watched_posts(app, backend):
    """add_watched POSTs to the backend and returns its body."""
    backend.return_value = fake_response(201, {"watched": {"tmdb_id": 348}})
    with app.test_request_context():
        assert api_client.add_watched(348) == {"watched": {"tmdb_id": 348}}

    assert backend.call_args.args == (
        "POST",
        f"{app.config['BACKEND_URL']}/profile/watched/348",
    )


def test_remove_watched_deletes(app, backend):
    """remove_watched DELETEs and handles the empty 204 response."""
    backend.return_value = fake_response(204)
    with app.test_request_context():
        assert api_client.remove_watched(348) is None

    assert backend.call_args.args == (
        "DELETE",
        f"{app.config['BACKEND_URL']}/profile/watched/348",
    )
