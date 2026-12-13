from main import get_config

def test_get_config_defaults(monkeypatch):
    monkeypatch.delenv("MONGO_URI", raising=False)
    monkeypatch.delenv("MONGO_DB", raising=False)
    config = get_config()
    assert config["mongo_uri"] == "mongodb://mongo:27017"
    assert config["mongo_db"] == "albert_planner"

def test_get_config_from_env(monkeypatch):
    monkeypatch.setenv("MONGO_URI", "mongodb://example:27017")
    monkeypatch.setenv("MONGO_DB", "other")
    assert get_config() == {"mongo_uri": "mongodb://example:27017", "mongo_db": "other"}