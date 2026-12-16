import pytest

from app import create_app
from engine.presets import PRESETS
from engine.validate import SLIDER_KEYS

SLIDERS = {key: 0.5 for key in SLIDER_KEYS}


@pytest.fixture
def client():
    return create_app().test_client()


def play_body(**overrides):
    body = {
        "bots": [{"id": "b1", "sliders": SLIDERS}, {"id": "b2", "sliders": SLIDERS}],
        "hands": 10,
        "seed": 7,
    }
    body.update(overrides)
    return body


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_presets_lists_every_preset(client):
    resp = client.get("/presets")
    assert resp.status_code == 200
    presets = resp.get_json()["presets"]
    assert [p["name"] for p in presets] == [p["name"] for p in PRESETS]
    assert all(set(p["sliders"]) == set(SLIDER_KEYS) for p in presets)


def test_play_returns_result_per_bot(client):
    resp = client.post("/play", json=play_body())
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["seed"] == 7
    assert data["hands_played"] == 10
    assert [r["bot_id"] for r in data["results"]] == ["b1", "b2"]
    assert sum(r["net_chips"] for r in data["results"]) == 0
    assert data["histories"] == []


def test_play_is_repeatable(client):
    first = client.post("/play", json=play_body(history_sample=2)).get_json()
    second = client.post("/play", json=play_body(history_sample=2)).get_json()
    assert first == second
    assert [h["hand_no"] for h in first["histories"]] == [1, 2]


def test_play_uses_request_settings(client):
    data = client.post(
        "/play", json=play_body(starting_stack=200, big_blind=10, history_sample=1)
    ).get_json()
    assert data["histories"][0]["actions"][1]["amount"] == 10
    assert all(abs(r["net_chips"]) <= 10 * 200 for r in data["results"])


def test_play_rejects_bad_request(client):
    resp = client.post("/play", json=play_body(hands=0))
    assert resp.status_code == 400
    assert "hands" in resp.get_json()["error"]


def test_play_rejects_non_json(client):
    resp = client.post("/play", data="nope", content_type="text/plain")
    assert resp.status_code == 400


def test_unknown_route_returns_json(client):
    resp = client.get("/nope")
    assert resp.status_code == 404
    assert resp.get_json() == {"error": "not found"}


def test_wrong_method_returns_json(client):
    resp = client.get("/play")
    assert resp.status_code == 405
    assert resp.get_json() == {"error": "method not allowed"}


def test_unexpected_error_returns_json():
    app = create_app()
    app.add_url_rule("/boom", "boom", lambda: 1 / 0)
    resp = app.test_client().get("/boom")
    assert resp.status_code == 500
    assert resp.get_json() == {"error": "internal error"}
