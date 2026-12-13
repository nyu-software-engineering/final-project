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


def test_play_rejects_bad_request(client):
    resp = client.post("/play", json=play_body(hands=0))
    assert resp.status_code == 400
    assert "hands" in resp.get_json()["error"]


def test_play_rejects_non_json(client):
    resp = client.post("/play", data="nope", content_type="text/plain")
    assert resp.status_code == 400