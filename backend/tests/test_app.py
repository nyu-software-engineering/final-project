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
