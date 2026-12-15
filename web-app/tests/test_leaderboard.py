"""Tests for the leaderboard page"""

from unittest.mock import Mock
import pytest
import requests


@pytest.fixture(name="mock_scores")
def fixture_mock_scores(monkeypatch):
    """Mock the leaderboard response from the game API"""
    response = Mock()
    response.json.return_value = {
        "scores": [
            {"player": "CAT", "score": 420},
            {"player": "ABC", "score": 350},
            {"player": "IVY", "score": 290},
        ]
    }
    mock_get = Mock(return_value=response)
    monkeypatch.setattr("app.requests.get", mock_get)
    return mock_get


def test_leaderboard_loads(client, mock_scores):
    """The leaderboard page loads successfully"""
    response = client.get("/leaderboard")
    assert response.status_code == 200
    assert b"Leaderboard" in response.data
    mock_scores.assert_called_once()


def test_leaderboard_shows_scores(client, mock_scores):
    """The leaderboard displays scores from the game API"""
    response = client.get("/leaderboard")
    assert b"CAT" in response.data
    assert b"420" in response.data
    mock_scores.assert_called_once()


def test_leaderboard_score_order(client, mock_scores):
    """The leaderboard preserves the ranking from the API"""
    response = client.get("/leaderboard")
    assert (
        response.data.index(b"CAT")
        < response.data.index(b"ABC")
        < response.data.index(b"IVY")
    )
    mock_scores.assert_called_once()


def test_home_shows_leaderboard_button(client, game_api):
    """The farm page has a button to the leaderboard"""
    response = client.get("/")
    assert b'action="/leaderboard"' in response.data
    assert b"Leaderboard" in response.data
    game_api["post"].assert_called_once()


def test_leaderboard_has_back_button(client, mock_scores):
    """The leaderboard has a button to return to the farm"""
    response = client.get("/leaderboard")
    assert b'action="/"' in response.data
    assert b"Back to Farm" in response.data
    mock_scores.assert_called_once()


def test_empty_leaderboard(client, mock_scores):
    """An empty leaderboard displays a message"""
    mock_scores.return_value.json.return_value = {"scores": []}
    response = client.get("/leaderboard")
    assert response.status_code == 200
    assert b"No scores yet!" in response.data


def test_leaderboard_api_unavailable(client, mock_scores):
    """An unavailable game API displays an error"""
    mock_scores.side_effect = requests.exceptions.ConnectionError()
    response = client.get("/leaderboard")
    assert response.status_code == 503
    assert b"Unable to load leaderboard" in response.data
