import pytest
import requests
from bson import ObjectId

from arena import engine_client
from arena.engine_client import EngineError, engine_url, play, play_request

BODY = {"bots": [], "hands": 1, "seed": 7, "history_sample": 0}


class FakeResponse:
    def __init__(self, status_code, body=None, text="", reason="Error"):
        self.status_code = status_code
        self.body = body
        self.text = text
        self.reason = reason

    def json(self):
        if self.body is None:
            raise ValueError("no json")
        return self.body


def use_fake_post(monkeypatch, result):
    calls = []

    def post(url, json, timeout):
        calls.append({"url": url, "json": json, "timeout": timeout})
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(engine_client.requests, "post", post)
    return calls


def test_engine_url_defaults_to_localhost(monkeypatch):
    monkeypatch.delenv("ENGINE_URL", raising=False)
    assert engine_url() == "http://localhost:5001"


def test_engine_url_comes_from_env_without_trailing_slash(monkeypatch):
    monkeypatch.setenv("ENGINE_URL", "http://engine:5001/")
    assert engine_url() == "http://engine:5001"


def test_play_request_uses_string_ids():
    bot_id = ObjectId()
    body = play_request(
        [{"_id": bot_id, "sliders": {"bluff": 0.2}}], hands=50, seed=3, history_sample=5
    )
    assert body == {
        "bots": [{"id": str(bot_id), "sliders": {"bluff": 0.2}}],
        "hands": 50,
        "seed": 3,
        "history_sample": 5,
    }


def test_play_posts_body_and_returns_json(monkeypatch):
    calls = use_fake_post(monkeypatch, FakeResponse(200, {"seed": 7, "results": []}))
    assert play(BODY, url="http://engine:5001") == {"seed": 7, "results": []}
    assert calls == [{"url": "http://engine:5001/play", "json": BODY, "timeout": 300}]


def test_play_uses_engine_url_by_default(monkeypatch):
    monkeypatch.setenv("ENGINE_URL", "http://example:9000")
    calls = use_fake_post(monkeypatch, FakeResponse(200, {}))
    play(BODY)
    assert calls[0]["url"] == "http://example:9000/play"


def test_bad_request_raises_with_engine_message(monkeypatch):
    use_fake_post(monkeypatch, FakeResponse(400, {"error": "hands must be 1-10000"}))
    with pytest.raises(EngineError, match="returned 400: hands must be 1-10000"):
        play(BODY)


def test_error_without_json_uses_text(monkeypatch):
    use_fake_post(monkeypatch, FakeResponse(502, text="Bad Gateway page"))
    with pytest.raises(EngineError, match="returned 502: Bad Gateway page"):
        play(BODY)


def test_error_with_unexpected_json_uses_reason(monkeypatch):
    use_fake_post(
        monkeypatch,
        FakeResponse(500, ["not", "a", "dict"], reason="Internal Server Error"),
    )
    with pytest.raises(EngineError, match="returned 500: Internal Server Error"):
        play(BODY)


def test_unreachable_engine_raises_engine_error(monkeypatch):
    use_fake_post(monkeypatch, requests.ConnectionError("connection refused"))
    with pytest.raises(
        EngineError, match="could not reach game engine: connection refused"
    ):
        play(BODY)
