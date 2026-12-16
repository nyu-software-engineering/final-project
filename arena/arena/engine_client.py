import os

import requests

DEFAULT_ENGINE_URL = "http://localhost:5001"
TIMEOUT_SECONDS = 300


class EngineError(Exception):
    pass


def engine_url():
    return os.environ.get("ENGINE_URL", DEFAULT_ENGINE_URL).rstrip("/")


def play_request(bots, hands, seed, history_sample=0):
    return {
        "bots": [{"id": str(bot["_id"]), "sliders": bot["sliders"]} for bot in bots],
        "hands": hands,
        "seed": seed,
        "history_sample": history_sample,
    }


def error_message(response):
    try:
        return response.json()["error"]
    except (ValueError, KeyError, TypeError):
        return response.text or response.reason


def play(body, url=None):
    try:
        response = requests.post(
            f"{url or engine_url()}/play", json=body, timeout=TIMEOUT_SECONDS
        )
    except requests.RequestException as error:
        raise EngineError(f"could not reach game engine: {error}") from error
    if response.status_code != 200:
        raise EngineError(
            f"game engine returned {response.status_code}: {error_message(response)}"
        )
    return response.json()
