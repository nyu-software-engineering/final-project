"""Tests for the home page."""


def test_home_page_loads(client):
    """The home page renders."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"Popcorn" in response.data


def test_home_page_links_to_both_modes(client):
    """Both mode choices link to their start pages."""
    response = client.get("/")
    assert b'href="/single/start"' in response.data
    assert b'href="/multi/start"' in response.data


def test_home_page_has_shared_nav(client):
    """The page uses base.html's nav and stylesheet."""
    response = client.get("/")
    assert b'href="/profile"' in response.data
    assert b"css/style.css" in response.data
