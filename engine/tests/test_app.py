from app import create_app


def test_health_does_not_require_mongo():
    response = create_app().test_client().get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_config_overrides_environment(monkeypatch):
    monkeypatch.setenv("MONGO_URI", "mongodb://mongo:27017")
    monkeypatch.setenv("MONGO_DB", "planner")
    app = create_app({"MONGO_DB": "test_planner"})
    assert app.config["MONGO_URI"] == "mongodb://mongo:27017"
    assert app.config["MONGO_DB"] == "test_planner"


def test_unknown_route_returns_json():
    response = create_app().test_client().get("/missing")
    assert response.status_code == 404
    assert response.json["error"]


def test_method_error_keeps_allowed_methods():
    response = create_app().test_client().post("/health")
    assert response.status_code == 405
    assert response.json["error"]
    assert "GET" in response.headers["Allow"]
