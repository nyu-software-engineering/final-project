from unittest.mock import patch

from pymongo.errors import ServerSelectionTimeoutError

from app import app


def test_health_checks_mongodb():
    with patch("app.mongo") as mongo:
        response = app.test_client().get("/health")

    mongo.admin.command.assert_called_once_with("ping")
    assert response.json == {"status": "ok"}


def test_health_when_database_cannot_be_reached():
    with patch("app.mongo") as mongo:
        mongo.admin.command.side_effect = ServerSelectionTimeoutError
        response = app.test_client().get("/health")

    assert response.status_code == 503
    assert response.json["dependency"] == "mongodb"


def test_create_room_endpoint():
    with patch("app.create_room") as create:
        create.return_value = {
            "room_code": "123456",
            "host_id": "player1",
            "status": "waiting",
            "players": [{"nickname": "Asri"}],
        }

        response = app.test_client().post("/rooms", json={"nickname": "Asri"})

    assert response.status_code == 201
    assert response.json["room_code"] == "123456"
    assert response.json["player_id"] == "player1"


def test_create_room_invalid_nickname():
    with patch("app.create_room") as create:
        create.side_effect = ValueError("Invalid nickname.")

        response = app.test_client().post("/rooms", json={"nickname": ""})

    assert response.status_code == 400


def test_create_room_missing_json():
    response = app.test_client().post("/rooms")

    assert response.status_code == 400


def test_create_room_database_unavailable():
    with patch("app.create_room") as create:
        create.side_effect = ServerSelectionTimeoutError

        response = app.test_client().post("/rooms", json={"nickname": "Asri"})

    assert response.status_code == 503
