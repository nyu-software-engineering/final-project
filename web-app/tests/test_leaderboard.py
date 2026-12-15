"""Tests for the leaderboard page"""


def test_leaderboard_loads(client):
    """The leaderboard page loads successfully"""
    response = client.get("/leaderboard")
    assert response.status_code == 200
    assert b"Leaderboard" in response.data


def test_leaderboard_shows_scores(client):
    """The leaderboard displays sample initials and scores"""
    response = client.get("/leaderboard")
    assert b"CAT" in response.data
    assert b"420" in response.data


def test_leaderboard_sorts_scores(client):
    """Higher scores appear before lower scores"""
    response = client.get("/leaderboard")
    assert response.data.index(b"CAT") < response.data.index(b"ABC")


def test_home_shows_leaderboard_button(client):
    """The farm page has a button to the leaderboard"""
    response = client.get("/")
    assert b'action="/leaderboard"' in response.data
    assert b"Leaderboard" in response.data


def test_leaderboard_has_back_button(client):
    """The leaderboard has a button to return to the farm"""
    response = client.get("/leaderboard")
    assert b'action="/"' in response.data
    assert b"Back to Farm" in response.data
