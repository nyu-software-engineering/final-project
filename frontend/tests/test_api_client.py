"""Tests for the backend API client."""

from unittest.mock import Mock

import pytest
import requests

from app import api_client


def test_get_genres_calls_seths_route(app, monkeypatch):
    """get_genres asks the backend's /movies/genres route."""
    response = Mock()
    response.json.return_value = {"genres": [{"id": 35, "name": "Comedy"}]}
    fake_get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", fake_get)

    with app.app_context():
        assert api_client.get_genres() == [{"id": 35, "name": "Comedy"}]

    assert fake_get.call_args.args[0] == f"{app.config['BACKEND_URL']}/movies/genres"


def test_backend_errors_become_backend_error(app, monkeypatch):
    """Network or HTTP errors are raised as BackendError."""

    def broken(*args, **kwargs):
        raise requests.ConnectionError("no backend")

    monkeypatch.setattr(requests, "get", broken)
    with app.app_context(), pytest.raises(api_client.BackendError):
        api_client.get_genres()
