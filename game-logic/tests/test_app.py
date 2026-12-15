"""Tests for the game API routes"""

import pytest

import config
import database


def start(client):
    """Create a game through the API and return its id"""
    return client.post("/games").get_json()["id"]


def act(client, game_id, body):
    """Send one plant, harvest, or swat action"""
    return client.post(f"/games/{game_id}/action", json=body)


def test_start_game(client):
    """A new game is created, saved, and returned"""
    response = client.post("/games")
    data = response.get_json()
    assert response.status_code == 201
    assert data["day"] == 1
    assert client.get(f"/games/{data['id']}").get_json() == data


def test_unknown_game_returns_404(client):
    """Every game route gives a JSON 404 for ids that don't exist"""
    for game_id in ("0" * 24, "not-an-id"):
        assert client.get(f"/games/{game_id}").status_code == 404
        for route in ("action", "end-day", "upgrade", "initials"):
            response = client.post(f"/games/{game_id}/{route}", json={})
            assert response.status_code == 404
    assert response.get_json() == {"error": "Not found"}


def test_plant_action_is_saved(client):
    """Planting changes the saved game, not just the response"""
    game_id = start(client)
    response = act(client, game_id, {"type": "plant", "row": 0, "col": 1})
    assert response.status_code == 200
    assert response.get_json()["plots"][0][1]["crop"] == 0
    assert client.get(f"/games/{game_id}").get_json()["plots"][0][1]["crop"] == 0


@pytest.mark.parametrize(
    "body, message",
    [
        ({"type": "dance", "row": 0, "col": 0}, "Unknown type"),
        ({}, "Unknown type"),
        ({"type": "harvest", "row": 0, "col": 0}, "nothing to harvest"),
        ({"type": "plant", "row": 9, "col": 0}, "outside the field"),
        ({"type": "plant"}, "whole numbers"),
    ],
)
def test_bad_actions_return_400_and_change_nothing(client, body, message):
    """Rejected actions explain why and leave the saved game alone"""
    game_id = start(client)
    response = act(client, game_id, body)
    assert response.status_code == 400
    assert message in response.get_json()["error"]
    assert client.get(f"/games/{game_id}").get_json()["energy"] == config.START_ENERGY


def test_end_day(client):
    """Ending the day moves to day 2"""
    game_id = start(client)
    assert client.post(f"/games/{game_id}/end-day").get_json()["day"] == 2


def test_upgrades(client, fake_db):
    """Upgrades are rejected without coins, and work once the player can pay"""
    game_id = start(client)
    url = f"/games/{game_id}/upgrade"
    assert client.post(url, json={"type": "energy"}).status_code == 400
    assert client.post(url, json={"type": "nope"}).status_code == 400

    fake_db[database.GAMES].update_one({}, {"$set": {"coins": 100}})
    energy = client.post(url, json={"type": "energy"}).get_json()
    assert energy["max_energy"] == config.START_ENERGY + config.ENERGY_UPGRADE_AMOUNT
    field = client.post(url, json={"type": "field"}).get_json()
    assert len(field["plots"]) == config.GRID_START + 1


def test_initials_rejected_before_the_season_ends(client):
    """Initials can only be saved on a finished game"""
    game_id = start(client)
    response = client.post(f"/games/{game_id}/initials", json={"initials": "ABC"})
    assert response.status_code == 400


def test_finish_season_and_reach_the_leaderboard(client, fake_db):
    """Play out a season, enter initials, and appear on the leaderboard"""
    game_id = start(client)
    fake_db[database.GAMES].update_one({}, {"$set": {"day": config.SEASON_DAYS}})
    assert client.post(f"/games/{game_id}/end-day").get_json()["status"] == "finished"

    response = client.post(f"/games/{game_id}/initials", json={"initials": "abc"})
    assert response.get_json()["player"] == "ABC"
    scores = client.get("/leaderboard").get_json()
    assert scores == {"scores": [{"player": "ABC", "score": 0}]}


def test_leaderboard_starts_empty(client):
    """With no finished games the list is empty"""
    assert client.get("/leaderboard").get_json() == {"scores": []}


def test_rules_lists_the_game_numbers(client):
    """The rules endpoint returns the numbers from config.py"""
    data = client.get("/rules").get_json()
    assert data["START_ENERGY"] == config.START_ENERGY
    assert data["SEASON_DAYS"] == config.SEASON_DAYS
