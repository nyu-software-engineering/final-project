"""Check the entry screen and its boundary with the game."""

from frontend.app import app


def test_homepage():
    """Keep score links on the monitor and in the hidden results menu."""
    client = app.test_client()
    page = client.get("/").get_data(as_text=True)
    home, game = page.split("<main ", 1)
    assert 'class="booting"' in home
    assert "SYSTEM ONLINE" in home and "Digital<br>Descent" in home
    assert 'id="start-descent">Start Descent' in home
    play, results = game.split('<nav class="results" aria-label="Game results" hidden>')
    for link in ('href="/leaderboard"', 'href="/player-stats"'):
        assert link in home and link not in play and link in results
    assert 'id="open-help"' in home and 'id="open-help"' not in game
    for part in (home, game):
        assert 'class="cursor"' in part and 'class="blink"' in part
    assert 'id="play-help"' in game
    assert page.count('id="game-help"') == 1
    assert "Hardware" in game and "<strong>0</strong> m" in game
    assert 'data-question-src="/static/question.js"' in game
    assert '<script src="/static/question.js"' not in page
    for path in ("/static/homepage.js", "/static/homepage.css"):
        assert path in page
        with client.get(path) as response:
            assert response.status_code == 200
            assert response.data
