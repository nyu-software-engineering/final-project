from app import create_app


def test_links_missing_json():
    client = create_app().test_client()
    response = client.post("/links")

    assert response.status_code == 400


def test_links_missing_assignments():
    client = create_app().test_client()

    response = client.post("/links", json={
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400


def test_links_invalid_assignments():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": "invalid",
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400


def test_links_missing_edit_url():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [],
    })

    assert response.status_code == 400


def test_links_missing_assignment_fields():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [{"person": "Alice"}],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400


def test_links_invalid_weekday():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [{
            "person": "Alice",
            "chore": "Laundry",
            "day": "invalid",
            "start_date": "2026-12-14",
            "end_date": "2027-01-31",
        }],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400


def test_links_invalid_date():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [{
            "person": "Alice",
            "chore": "Laundry",
            "day": "mon",
            "start_date": "invalid",
            "end_date": "2027-01-31",
        }],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400
