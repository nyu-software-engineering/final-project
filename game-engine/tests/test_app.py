# test for the game engine
from app import app


def test_health():
    # testing the health endpoint
    client = app.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "good"}
