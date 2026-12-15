"""Verify leaderboard navigation in the Digital Descent preview."""

from frontend.app import app


def test_leaderboard_navigation():
    """Follow the game link and check the return destination and assets."""
    client = app.test_client()
    game = client.get("/").get_data(as_text=True)
    assert 'href="/leaderboard">Leaderboard</a>' in game
    response = client.get("/leaderboard")
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "<h1>Leaderboard</h1>" in page
    assert 'href="/">← Back to game</a>' in page
    for asset in ("game.css", "leaderboard.css", "leaderboard.js"):
        path = f"/static/{asset}"
        assert path in page
        with client.get(path) as result:
            assert result.status_code == 200
            assert result.data
