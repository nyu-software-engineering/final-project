"""Check the player stats page."""

from frontend.app import app


def test_player_stats_preview():
    """Check navigation, shared styling and initial loading state."""
    client = app.test_client()
    board = client.get("/leaderboard").get_data(as_text=True)
    assert 'href="/player-stats"' in board
    response = client.get("/player-stats")
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert 'href="/leaderboard"' in page
    assert 'role="status">Loading' in page
    assert "<tbody></tbody>" in page
    assert "<table hidden" in page
    assert "Sample" not in page
    for field in (
        "total_games_played",
        "highest_score",
        "average_score",
        "total_points_earned",
    ):
        assert f'<dd id="{field}">—</dd>' in page
    for asset in ("game.css", "leaderboard.css", "player_stats.css", "player_stats.js"):
        path = f"/static/{asset}"
        assert path in page
        with client.get(path) as result:
            assert result.status_code == 200


def test_game_and_score_page_navigation():
    """Each page links directly to both other pages."""
    client = app.test_client()
    destinations = {
        "/": "← Back to game",
        "/leaderboard": "Leaderboard",
        "/player-stats": "Player Stats",
    }
    for source in destinations:
        response = client.get(source)
        assert response.status_code == 200
        page = response.get_data(as_text=True)
        for path, label in destinations.items():
            if path != source:
                assert f'href="{path}">{label}</a>' in page
