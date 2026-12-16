"""Fixtures for pytest-flask. This file also makes the app importable in tests"""

from unittest.mock import Mock
import pytest

from app import app as flask_app


@pytest.fixture(name="app")
def fixture_app():
    """Provide the Flask app to pytest-flask"""
    return flask_app


@pytest.fixture
def game_api(monkeypatch):
    """Mock the game API responses"""
    state = {
        "id": "game-123",
        "player": None,
        "day": 1,
        "energy": 5,
        "max_energy": 5,
        "coins": 10,
        "score": 0,
        "status": "active",
        "plots": [[{"crop": None, "bug": False} for _ in range(3)] for _ in range(3)],
    }

    config = {
        "SEASON_DAYS": 30,
        "RIPE_GROWTH": 3,
        "PLANT_COINS": 2,
        "PLANT_ENERGY": 1,
        "HARVEST_ENERGY": 1,
        "SWAT_ENERGY": 1,
        "START_ENERGY": 5,
        "ENERGY_UPGRADE_AMOUNT": 5,
        "ENERGY_UPGRADE_COSTS": [20, 40, 60],
        "MAX_ENERGY": 20,
        "GRID_MAX": 5,
        "EXPAND_COSTS": {"4": 30, "5": 60},
    }

    def get_response(url, **_kwargs):
        """Return the requested game data or configuration"""
        response = Mock()
        if url.endswith("/rules"):
            response.json.return_value = config
        else:
            response.json.return_value = state
        return response

    post_response = Mock()
    post_response.json.return_value = state
    mock_get = Mock(side_effect=get_response)
    mock_post = Mock(return_value=post_response)
    monkeypatch.setattr("app.requests.get", mock_get)
    monkeypatch.setattr("app.requests.post", mock_post)
    return {
        "get": mock_get,
        "post": mock_post,
        "state": state,
    }
