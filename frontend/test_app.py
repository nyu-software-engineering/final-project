"""Check the Digital Descent page and its static assets."""

from frontend.app import app


def test_initial_scene():
    """A fresh visit shows the terminal at zero depth."""
    response = app.test_client().get("/")
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "Hardware" in page
    assert "<strong>0</strong> m" in page
    assert 'class="cursor"' in page
    assert 'class="blink"' in page


def test_board_assets():
    """The page links to a stylesheet with a reachable circuit board."""
    client = app.test_client()
    assert b"/static/game.css" in client.get("/").data
    with client.get("/static/game.css") as css:
        assert css.mimetype == "text/css"
        assert b"url(board.svg)" in css.data
    with client.get("/static/board.svg") as board:
        assert board.mimetype == "image/svg+xml"
        assert board.status_code == 200


def test_descent_script():
    """The rendered game loads the JavaScript served by Flask."""
    client = app.test_client()
    assert b'<script src="/static/descent.js">' in client.get("/").data
    with client.get("/static/descent.js") as script:
        assert script.status_code == 200
        assert script.mimetype in {"text/javascript", "application/javascript"}
        assert b"function showAward(" in script.data


def test_points_input():
    """Declare a required nonnegative integer input for preview awards."""
    page = app.test_client().get("/").get_data(as_text=True)
    assert '<input id="points" type="number" min="0" required' in page
    assert '<button id="preview">' in page
