"""Tests for the initials submission form"""

from unittest.mock import Mock
import requests


def finish_game(client, game_api):
    """Set up a finished game for testing"""
    with client.session_transaction() as session:
        session["game_id"] = "game-123"
    game_api["state"]["status"] = "finished"
    game_api["state"]["day"] = 30
    game_api["state"]["score"] = 420


def test_initials_form_hidden_during_game(client, game_api):
    """Active games do not display the initials form"""
    response = client.get("/")
    assert b'action="/initials"' not in response.data
    game_api["post"].assert_called_once()


def test_initials_form_shown_after_season(client, game_api):
    """Finished games display the final score and initials form"""
    finish_game(client, game_api)
    response = client.get("/")
    assert response.status_code == 200
    assert b"Final score: 420" in response.data
    assert b'action="/initials"' in response.data
    assert b"Submit Score" in response.data


def test_submit_initials(client, game_api):
    """Submitting initials sends them to the game API"""
    finish_game(client, game_api)
    response = client.post("/initials", data={"initials": "CAT"})
    assert response.status_code == 303
    game_api["post"].assert_called_once_with(
        f"{client.application.config['GAME_API_URL']}/games/game-123/initials",
        json={"initials": "CAT"},
        timeout=5,
    )


def test_saved_initials_are_displayed(client, game_api):
    """Submitted initials are displayed after saving"""
    finish_game(client, game_api)
    game_api["state"]["player"] = "CAT"
    response = client.get("/")
    assert b"Score submitted as CAT!" in response.data
    assert b"View Leaderboard" in response.data
    assert b'action="/initials"' not in response.data


def test_invalid_initials(client, game_api):
    """Rejected initials display an error message"""
    finish_game(client, game_api)
    error_response = Mock(status_code=400)
    error_response.json.return_value = {"error": "Initials must be exactly 3 letters"}
    error_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
        response=error_response
    )
    game_api["post"].return_value = error_response
    response = client.post("/initials", data={"initials": "AB"}, follow_redirects=True)
    assert b"Initials must be exactly 3 letters" in response.data
    assert b'action="/initials"' in response.data


def test_duplicate_initials_submission(client, game_api):
    """An already submitted score cannot be submitted again"""
    finish_game(client, game_api)
    game_api["state"]["player"] = "CAT"
    error_response = Mock(status_code=400)
    error_response.json.return_value = {"error": "Initials have already been submitted"}
    error_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
        response=error_response
    )
    game_api["post"].return_value = error_response
    response = client.post("/initials", data={"initials": "ABC"}, follow_redirects=True)
    assert b"Initials have already been submitted" in response.data
    assert b"Score submitted as CAT!" in response.data
