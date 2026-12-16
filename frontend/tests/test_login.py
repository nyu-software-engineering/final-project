"""Verify the login form is separate from gameplay."""

from frontend.app import app


def test_login_form():
    """Render accessible fields without embedding session or credential values."""
    response = app.test_client().get("/login")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    page = response.get_data(as_text=True)
    assert '<h1 id="access-title">System Access</h1>' in page
    assert "CS Krillion" in page and "Digital Descent" in page
    assert '<form id="access" method="post" hidden>' in page
    assert 'autocomplete="username"' in page
    assert 'type="password" autocomplete="current-password"' in page
    assert 'id="logout"' in page and 'id="switch-mode"' in page
    assert "/static/auth.js" in page
    assert "Set-Cookie" not in response.headers
    assert app.test_client().post("/login").status_code == 405


def test_login_assets():
    """Use the Hardware scene and its motion preference rules on the login page."""
    client = app.test_client()
    page = client.get("/login").get_data(as_text=True)
    assert 'class="board left"' in page and 'class="board right"' in page
    assert 'class="blink"' in page
    for path in ("/static/game.css", "/static/login.css"):
        assert path in page
        with client.get(path) as response:
            assert response.status_code == 200
            assert response.mimetype == "text/css"
    with client.get("/static/game.css") as styles:
        assert b"prefers-reduced-motion: reduce" in styles.data


def test_login_and_game_are_separate():
    """Opening the entrance must leave the original game available at root."""
    client = app.test_client()
    login = client.get("/login").data
    game = client.get("/").data
    for marker in (
        b"descent.js",
        b"question.js",
        b'id="round-progress"',
        b'id="answer"',
    ):
        assert marker not in login
        assert marker in game
    assert b"login.css" not in game
