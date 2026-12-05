from unittest.mock import patch

import requests

from app import app


def test_index():
    response = app.test_client().get("/")
    assert response.status_code == 200


def test_health_checks_configured_service(monkeypatch):
    monkeypatch.setenv("BACKEND_URL", "http://internal:8000/")

    with patch("app.requests.get") as get:
        get.return_value.ok = True
        response = app.test_client().get("/health")

    get.assert_called_once_with("http://internal:8000/health", timeout=4)
    assert response.json == {"status": "ok"}


def test_health_when_service_returns_an_error():
    with patch("app.requests.get") as get:
        get.return_value.ok = False
        response = app.test_client().get("/health")

    assert response.status_code == 503


def test_health_when_service_cannot_be_reached():
    with patch("app.requests.get", side_effect=requests.Timeout):
        response = app.test_client().get("/health")

    assert response.status_code == 503
    assert response.json["dependency"] == "service"
