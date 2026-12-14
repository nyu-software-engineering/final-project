import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_assign_returns_schedule(client):
    body = {
        "roommates": [
            {"name": "pope", "free_days": ["mon", "thu"]},
            {"name": "adil", "free_days": ["mon"]},
        ],
        "chores": [
            {"name": "trash", "times_per_week": 2,
             "start_date": "2026-12-14", "end_date": "2027-05-15"}
        ],
    }
    response = client.post("/assign", json=body)
    assert response.status_code == 200
    data = response.get_json()
    assert [(a["day"], a["person"]) for a in data["assignments"]] == [
        ("mon", "adil"),
        ("thu", "pope"),
    ]
    assert data["unassigned"] == []


def test_assign_rejects_broken_json(client):
    response = client.post("/assign", data="{not json", content_type="application/json")
    assert response.status_code == 400
    assert "valid JSON" in response.get_json()["error"]


def test_assign_rejects_missing_content_type(client):
    response = client.post("/assign", data='{"roommates": [], "chores": []}')
    assert response.status_code == 400


def test_assign_rejects_invalid_body(client):
    response = client.post("/assign", json={"roommates": [], "chores": "trash"})
    assert response.status_code == 400
    assert "'chores'" in response.get_json()["error"]


def test_assign_only_allows_post(client):
    assert client.get("/assign").status_code == 405
