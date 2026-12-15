from app import create_app
from urllib.parse import urlparse, parse_qs


def test_links_single_assignment():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [
            {
                "person": "Alice",
                "chore": "Laundry",
                "day": "mon",
                "start_date": "2026-12-14",
                "end_date": "2027-01-31",
            }
        ],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 200

    links = response.get_json()["links"]

    assert "Alice" in links
    assert len(links["Alice"]) == 1
    assert links["Alice"][0]["chore"] == "Laundry"
    assert links["Alice"][0]["day"] == "mon"

    params = parse_qs(urlparse(links["Alice"][0]["url"]).query)

    assert params["text"] == ["Laundry"]
    assert params["dates"] == ["20261214/20261215"]
    assert params["details"] == [
        "Created with ChoreCal\nEdit at: https://example.com/h/abc123"
    ]


def test_links_multiple_roommates():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [
            {
                "person": "Alice",
                "chore": "Laundry",
                "day": "mon",
                "start_date": "2026-12-14",
                "end_date": "2027-01-31",
            },
            {
                "person": "Bob",
                "chore": "Dishes",
                "day": "tue",
                "start_date": "2026-12-14",
                "end_date": "2027-01-31",
            },
            {
                "person": "Alice",
                "chore": "Trash",
                "day": "fri",
                "start_date": "2026-12-14",
                "end_date": "2027-01-31",
            },
        ],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 200

    links = response.get_json()["links"]

    assert len(links) == 2
    assert len(links["Alice"]) == 2
    assert len(links["Bob"]) == 1
