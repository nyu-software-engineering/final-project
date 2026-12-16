"""Check the live question interface."""

from frontend.app import app


def test_question_form():
    """Render an accessible native form with result links."""
    page = app.test_client().get("/").get_data(as_text=True)
    _, form = page.split('<form id="question"', 1)
    assert 'href="/leaderboard"' in form and 'href="/player-stats"' in form
    assert "Development sample" not in form
    assert 'id="round-progress"' in form
    assert 'id="countdown" role="timer"' in form
    assert 'id="score"' in form
    assert "Loading question" in form
    assert 'id="question-action" hidden' in form
    assert '<label for="answer">' in form
    assert '<input id="answer" type="text"' in form
    assert '<button type="submit" disabled>Submit</button>' in form
    assert 'id="answer-status" role="status"' in form


def test_question_assets():
    """Both panel assets are linked and served by the existing app."""
    client = app.test_client()
    page = client.get("/").get_data(as_text=True)
    for path in ("/static/interface.css", "/static/question.js"):
        assert path in page
        with client.get(path) as response:
            assert response.status_code == 200
            assert response.data
