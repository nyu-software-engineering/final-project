"""Tests for the web app"""

from unittest.mock import Mock
import requests


def api_url(client, path):
    """Build the game API URL"""
    return f"{client.application.config['GAME_API_URL']}{path}"


def set_game(client):
    """Set the current saved game in the session"""
    with client.session_transaction() as session:
        session["game_id"] = "game-123"


def test_health(client):
    """The health route reports ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_home_shows_a_fresh_farm(client, game_api):
    """The home page loads and starts a game"""
    response = client.get("/")
    assert response.status_code == 200
    assert b"Strawberry Field" in response.data
    game_api["post"].assert_called_once_with(
        api_url(client, "/games"),
        json=None,
        timeout=5,
    )
    with client.session_transaction() as session:
        assert session["game_id"] == "game-123"


def test_home_loads_existing_game(client, game_api):
    """The home page retrieves an existing saved game"""
    set_game(client)
    response = client.get("/")
    assert response.status_code == 200
    game_api["get"].assert_any_call(
        api_url(client, "/games/game-123"),
        timeout=5,
    )
    game_api["post"].assert_not_called()


def test_new_game_resets_the_farm(client, game_api):
    """New Game throws away progress"""
    with client.session_transaction() as session:
        session["game_id"] = "old-game"
    response = client.post("/new-game")
    assert response.status_code == 303
    game_api["post"].assert_called_once_with(
        api_url(client, "/games"),
        json=None,
        timeout=5,
    )
    with client.session_transaction() as session:
        assert session["game_id"] == "game-123"


def test_plant_sends_action(client, game_api):
    """Planting sends the correct action to the game API"""
    set_game(client)
    response = client.post("/plant/0/0")
    assert response.status_code == 303
    game_api["post"].assert_called_once_with(
        api_url(client, "/games/game-123/action"),
        json={"type": "plant", "row": 0, "col": 0},
        timeout=5,
    )


def test_harvest_sends_action(client, game_api):
    """Harvesting sends the correct action to the game API"""
    set_game(client)
    response = client.post("/harvest/0/0")
    assert response.status_code == 303
    game_api["post"].assert_called_once_with(
        api_url(client, "/games/game-123/action"),
        json={"type": "harvest", "row": 0, "col": 0},
        timeout=5,
    )


def test_swat_sends_action(client, game_api):
    """Swatting sends the correct action to the game API"""
    set_game(client)
    response = client.post("/swat/0/0")
    assert response.status_code == 303
    game_api["post"].assert_called_once_with(
        api_url(client, "/games/game-123/action"),
        json={"type": "swat", "row": 0, "col": 0},
        timeout=5,
    )


def test_failed_action_shows_a_message(client, game_api):
    """A rejected action explains why"""
    set_game(client)
    error_response = Mock(status_code=400)
    error_response.json.return_value = {"error": "There is nothing to harvest here"}
    error_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
        response=error_response
    )
    game_api["post"].return_value = error_response
    response = client.post("/harvest/0/0", follow_redirects=True)
    assert b"nothing to harvest" in response.data


def test_end_day_advances_the_day(client, game_api):
    """Ending the day sends the correct request"""
    set_game(client)
    response = client.post("/end-day")
    assert response.status_code == 303
    game_api["post"].assert_called_once_with(
        api_url(client, "/games/game-123/end-day"),
        json=None,
        timeout=5,
    )


def test_end_day_after_the_season_shows_a_message(client, game_api):
    """A finished game can't advance, and the player sees why"""
    set_game(client)
    game_api["state"]["status"] = "finished"
    error_response = Mock(status_code=400)
    error_response.json.return_value = {"error": "The season is over"}
    error_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
        response=error_response
    )
    game_api["post"].return_value = error_response
    response = client.post("/end-day", follow_redirects=True)
    assert b"season is over" in response.data


def test_action_without_game(client, game_api):
    """An action without a saved game redirects to the farm"""
    response = client.post("/plant/0/0")
    assert response.status_code == 303
    game_api["post"].assert_not_called()


def test_game_api_unavailable(client, game_api):
    """An unavailable game API displays an error"""
    game_api["post"].side_effect = requests.exceptions.ConnectionError()
    response = client.get("/")
    assert response.status_code == 503
    assert b"Unable to connect to the game service" in response.data


def test_upgrade_sends_action(client, game_api):
    """Buying an upgrade sends the right request to the game API"""
    set_game(client)
    response = client.post("/upgrade/energy")
    assert response.status_code == 303
    game_api["post"].assert_called_once_with(
        api_url(client, "/games/game-123/upgrade"),
        json={"type": "energy"},
        timeout=5,
    )


def test_field_upgrade_hidden_at_max_size(client, game_api):
    """A full-size field has no expand button"""
    row = [{"crop": None, "bug": False} for _ in range(5)]
    game_api["state"]["plots"] = [list(row) for _ in range(5)]
    response = client.get("/")
    assert b"/upgrade/field" not in response.data
