from builder import home_counts


def test_home_counts(db):
    db.bots.insert_many([{"name": "a"}, {"name": "b"}])
    db.matches.insert_one({"seed": 1})
    statuses = ["queued", "running", "done", "failed"]
    db.tournaments.insert_many([{"status": status} for status in statuses])
    assert home_counts(db) == {"bots": 2, "matches": 1, "pending": 2}


def test_home_page_uses_the_base_layout(client):
    response = client.get("/")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "<title>Home - Poker Bot Arena</title>" in text
    assert 'href="/leaderboard"' in text


def test_home_tab_is_active_on_home(client):
    text = client.get("/").get_data(as_text=True)
    assert 'rs-tab is-active" href="/"' in text


def test_results_pages_share_the_layout_and_nav(client):
    text = client.get("/leaderboard").get_data(as_text=True)
    assert "<title>Leaderboard - Poker Bot Arena</title>" in text
    assert 'href="/"' in text
