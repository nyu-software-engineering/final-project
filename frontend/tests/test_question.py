"""Check the sample question and the independent descent preview."""

from frontend.app import app


def test_question_form():
    """Render an accessible native form separate from the points controls."""
    page = app.test_client().get("/").get_data(as_text=True)
    preview, form = page.split('<form id="question"', 1)
    assert 'id="points"' in preview and 'id="preview"' in preview
    assert "Development sample" in form
    assert "Question 1 of 7" in form
    assert "Name a programming language." in form
    assert '<label for="answer">' in form
    assert '<input id="answer" type="text"' in form
    assert '<button type="submit">Submit</button>' in form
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
