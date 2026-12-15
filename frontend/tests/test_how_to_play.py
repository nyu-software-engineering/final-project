"""Check game help rendering and asset delivery."""

from frontend.app import app


def test_game_help():
    """Keep help inside the game and separate from the answer form."""
    client = app.test_client()
    page = client.get("/").get_data(as_text=True)
    nav = page.split("<nav", 1)[1].split("</nav>", 1)[0]
    assert (
        nav.index("Leaderboard") < nav.index("Player Stats") < nav.index("How to Play")
    )
    assert 'type="button" id="open-help"' in nav
    assert 'aria-controls="game-help"' in nav
    dialog = page.split('<dialog id="game-help"', 1)[1].split("</dialog>", 1)[0]
    assert 'aria-labelledby="help-title"' in dialog
    assert 'id="help-title"' in dialog
    assert dialog.count('type="button"') == 2
    for rule in (
        "7 questions",
        "Rarer answers earn more points",
        "1 point = 10 meters",
        "7,000 meters",
        "Hardware → Memory → Network → Computer Core",
        "100 points on one answer",
        "golden cursor for the rest of the game",
    ):
        assert rule in dialog
    for path in ("/static/how-to-play.js", "/static/how-to-play.css"):
        assert path in page
        with client.get(path) as response:
            assert response.status_code == 200
