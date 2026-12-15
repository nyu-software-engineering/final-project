"""Tests for the profile page (the backend is faked)."""

import pytest

from app import api_client, auth_state

ALIEN = {
    "tmdb_id": 348,
    "title": "Alien",
    "poster_url": "https://image.tmdb.org/t/p/w500/alien.jpg",
    "release_year": 1979,
    "rating": 8.2,
}
NO_POSTER = {"tmdb_id": 1, "title": "Mystery", "poster_url": None}


def profile_body(watched):
    """Build a backend /profile response."""
    return {
        "account": {"id": "abc", "username": "movie_fan"},
        "watched": watched,
        "watched_count": len(watched),
    }


def raise_(error):
    """Return a function that raises ``error``."""

    def raiser(*_args, **_kwargs):
        raise error

    return raiser


@pytest.fixture(name="signed_in")
def fixture_signed_in(client):
    """Sign the test client in."""
    with client.session_transaction() as session:
        session[auth_state.TOKEN_KEY] = "tok"
        session[auth_state.USERNAME_KEY] = "movie_fan"
    return client


def test_guest_is_sent_to_login(client):
    """Guests are redirected to log in."""
    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login?next=/profile"


def test_profile_lists_watched_movies(signed_in, monkeypatch):
    """Watched movies are shown with posters, year and rating."""
    monkeypatch.setattr(
        api_client, "get_profile", lambda: profile_body([ALIEN, NO_POSTER])
    )

    html = signed_in.get("/profile").get_data(as_text=True)

    assert "movie_fan" in html
    assert "2 movies watched" in html
    assert "Alien" in html and "1979" in html and "8.2" in html
    assert ALIEN["poster_url"] in html
    assert 'class="poster-missing">Mystery' in html
    assert "/profile/watched/348/remove" in html


def test_empty_profile(signed_in, monkeypatch):
    """A new account sees an explanation instead of an empty grid."""
    monkeypatch.setattr(api_client, "get_profile", lambda: profile_body([]))

    html = signed_in.get("/profile").get_data(as_text=True)

    assert "0 movies watched" in html
    assert "Nothing here yet" in html


def test_one_movie_is_singular(signed_in, monkeypatch):
    """The count reads '1 movie', not '1 movies'."""
    monkeypatch.setattr(api_client, "get_profile", lambda: profile_body([ALIEN]))

    assert "1 movie watched" in signed_in.get("/profile").get_data(as_text=True)


def test_backend_down_shows_error(signed_in, monkeypatch):
    """A backend outage shows a friendly error."""
    monkeypatch.setattr(
        api_client, "get_profile", raise_(api_client.BackendError("down"))
    )

    response = signed_in.get("/profile")

    assert response.status_code == 503
    assert "Couldn&#39;t load your profile" in response.get_data(as_text=True)


def test_expired_token_sends_to_login(signed_in, monkeypatch):
    """A token the backend rejects sends the user to log in."""
    monkeypatch.setattr(
        api_client, "get_profile", raise_(api_client.NotSignedIn("expired"))
    )

    response = signed_in.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login?next=/profile"


def test_remove_movie(signed_in, monkeypatch):
    """Removing a movie calls the backend and returns to the profile."""
    removed = []
    monkeypatch.setattr(api_client, "remove_watched", removed.append)
    monkeypatch.setattr(api_client, "get_profile", lambda: profile_body([]))

    response = signed_in.post("/profile/watched/348/remove", follow_redirects=True)

    assert removed == [348]
    assert "Removed from your watched list." in response.get_data(as_text=True)


def test_remove_movie_failure(signed_in, monkeypatch):
    """A failed removal shows an error message."""
    monkeypatch.setattr(
        api_client, "remove_watched", raise_(api_client.BackendError("down"))
    )
    monkeypatch.setattr(api_client, "get_profile", lambda: profile_body([ALIEN]))

    response = signed_in.post("/profile/watched/348/remove", follow_redirects=True)

    assert "Couldn&#39;t remove that movie" in response.get_data(as_text=True)


def test_add_watched_returns_to_sending_page(signed_in, monkeypatch):
    """Results pages can post here and get sent back with ``next``."""
    monkeypatch.setattr(api_client, "add_watched", lambda tmdb_id: {"watched": ALIEN})

    response = signed_in.post("/profile/watched/348", data={"next": "/multi/start"})

    assert response.status_code == 302
    assert response.headers["Location"] == "/multi/start"
    with signed_in.session_transaction() as session:
        assert session["_flashes"] == [("message", "Added Alien to your watched list.")]


def test_add_watched_ignores_outside_redirects(signed_in, monkeypatch):
    """``next`` can't send users to another site."""
    monkeypatch.setattr(api_client, "add_watched", lambda tmdb_id: {"watched": ALIEN})

    response = signed_in.post(
        "/profile/watched/348", data={"next": "//evil.example.com"}
    )

    assert response.headers["Location"] == "/profile"


def test_add_watched_failure(signed_in, monkeypatch):
    """A failed add flashes an error and still redirects."""
    monkeypatch.setattr(
        api_client, "add_watched", raise_(api_client.BackendError("down"))
    )

    response = signed_in.post("/profile/watched/348")

    assert response.status_code == 302
    with signed_in.session_transaction() as session:
        assert session["_flashes"][0][0] == "error"


@pytest.mark.parametrize(
    "path, name",
    [
        ("/profile/watched/348", "add_watched"),
        ("/profile/watched/348/remove", "remove_watched"),
    ],
)
def test_actions_with_expired_token_send_to_login(signed_in, monkeypatch, path, name):
    """Add and remove also send users with expired tokens to log in."""
    monkeypatch.setattr(api_client, name, raise_(api_client.NotSignedIn("expired")))

    response = signed_in.post(path)

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login?next=")
