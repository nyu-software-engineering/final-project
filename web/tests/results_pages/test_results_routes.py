import pytest
from bson import ObjectId


def page(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_leaderboard_page(client, league):
    text = page(client, "/leaderboard")
    assert all(part in text for part in ["Ace", "1216", "1-1-0", "+300"])


def test_empty_pages(client):
    assert "No bots have played yet" in page(client, "/leaderboard")
    assert "at least two bots" in page(client, "/head-to-head")
    assert "No matches found" in page(client, "/matches")


def test_head_to_head_cells_link_to_matches(client, league):
    text = page(client, "/head-to-head")
    assert f"bot={league['a']}" in text and f"vs={league['b']}" in text


def test_matches_page_filters(client, league):
    assert "3 matches" in page(client, "/matches?page=abc")
    assert "1 match</p>" in page(client, f"/matches?bot={league['a']}&vs={league['b']}")
    text = page(client, f"/matches?tournament={league['tournament']}")
    assert "2 matches" in text and "Tournament" in text


def test_matches_page_paginates(client, db):
    db.matches.insert_many([{"results": [], "created_at": i} for i in range(30)])
    assert "Page 1 of 2" in page(client, "/matches")
    assert "Newer" in page(client, "/matches?page=2")


def test_match_page(client, league):
    text = page(client, f"/matches/{league['m1']}")
    assert f"/matches/{league['m1']}/hands/1" in text
    assert "(three of a kind)" in text
    assert "No hand histories were saved" in page(client, f"/matches/{league['m2']}")


@pytest.mark.parametrize(
    "url",
    ["/matches/not-an-id", f"/matches/{ObjectId()}", "/matches/not-an-id/hands/1"],
)
def test_missing_pages(client, league, url):
    assert client.get(url).status_code == 404


def test_stylesheet_is_served(client):
    response = client.get("/results-static/results.css")
    assert response.status_code == 200
    response.close()
