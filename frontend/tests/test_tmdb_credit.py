"""Every page must credit TMDB, as its API terms require."""

from app import api_client


def test_pages_show_tmdb_credit(client, monkeypatch):
    """The shared layout's footer carries the TMDB notice and link."""
    monkeypatch.setattr(api_client, "get_genres", lambda: [])

    html = client.get("/multi/start").get_data(as_text=True)

    assert (
        "This product uses the TMDB API but is not endorsed or certified by TMDB."
        in html
    )
    assert 'href="https://www.themoviedb.org/"' in html
    assert "img/tmdb-logo.svg" in html


def test_tmdb_logo_is_served(client):
    """The logo file the footer points to exists."""
    response = client.get("/static/img/tmdb-logo.svg")

    assert response.status_code == 200
    assert response.mimetype == "image/svg+xml"
