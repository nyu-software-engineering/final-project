"""Tests for the web app"""


def test_health(client):
    """The health route reports ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def set_farm(client, **changes):
    """Change the fields of the farm stored in the session"""
    with client.session_transaction() as session:
        for key, value in changes.items():
            session[key] = value


def set_plot(client, row, col, **plot):
    """Change one plot of the farm stored in the session"""
    with client.session_transaction() as session:
        plots = session["plots"]
        plots[row][col] = {"crop": None, "bug": False, **plot}
        session["plots"] = plots  # Reassigning makes Flask save the change


def test_home_shows_a_fresh_farm(client):
    """The home page loads and starts a game"""
    response = client.get("/")
    assert response.status_code == 200
    assert b"Strawberry Field" in response.data


def test_new_game_resets_the_farm(client):
    """New Game throws away progress"""
    client.post("/new-game")
    client.post("/plant/0/0")
    assert client.post("/new-game").status_code == 303
    with client.session_transaction() as session:
        assert session["plots"][0][0]["crop"] is None
        assert session["day"] == 1


def test_plant_spends_energy_and_coins(client):
    """Planting puts a seed in the plot and charges for it"""
    config = client.application.config
    client.post("/new-game")
    client.post("/plant/0/0")
    with client.session_transaction() as session:
        assert session["plots"][0][0]["crop"] == 0
        assert session["energy"] == config["START_ENERGY"] - config["PLANT_ENERGY"]
        assert session["coins"] == config["START_COINS"] - config["PLANT_COINS"]


def test_harvest_pays_out(client):
    """Harvesting a ripe crop clears the plot and adds score"""
    config = client.application.config
    client.post("/new-game")
    set_plot(client, 0, 0, crop=config["RIPE_GROWTH"])
    client.post("/harvest/0/0")
    with client.session_transaction() as session:
        assert session["plots"][0][0]["crop"] is None
        assert session["score"] == config["HARVEST_SCORE"]


def test_swat_removes_the_bug(client):
    """Swatting clears the bug from the plot"""
    client.post("/new-game")
    set_plot(client, 0, 0, bug=True)
    client.post("/swat/0/0")
    with client.session_transaction() as session:
        assert not session["plots"][0][0]["bug"]


def test_failed_action_shows_a_message_and_changes_nothing(client):
    """A rejected action explains why and doesn't spend energy"""
    client.post("/new-game")
    response = client.post("/harvest/0/0", follow_redirects=True)
    assert b"nothing to harvest" in response.data
    with client.session_transaction() as session:
        assert session["energy"] == client.application.config["START_ENERGY"]


def test_end_day_advances_the_day(client):
    """Ending the day moves to day 2"""
    client.post("/new-game")
    client.post("/end-day")
    with client.session_transaction() as session:
        assert session["day"] == 2


def test_end_day_after_the_season_shows_a_message(client):
    """A finished game can't advance, and the player sees why"""
    client.post("/new-game")
    set_farm(client, status="finished")
    response = client.post("/end-day", follow_redirects=True)
    assert b"season is over" in response.data
