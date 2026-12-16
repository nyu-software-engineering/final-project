import pytest

from engine.validate import (
    SLIDER_KEYS,
    ValidationError,
    validate_play_request,
    validate_sliders,
)

SLIDERS = {key: 0.5 for key in SLIDER_KEYS}
ONE_BOT = [{"id": "b1", "sliders": SLIDERS}]


def body(**overrides):
    data = {
        "bots": [{"id": "b1", "sliders": SLIDERS}, {"id": "b2", "sliders": SLIDERS}],
        "hands": 10,
        "seed": 7,
    }
    data.update(overrides)
    return data


def test_defaults_filled_in():
    req = validate_play_request(body())
    assert req["starting_stack"] == 1000
    assert req["big_blind"] == 20
    assert req["history_sample"] == 0


def test_sliders_accept_ints_at_bounds():
    sliders = dict(SLIDERS, tightness=0, aggression=1)
    clean = validate_sliders(sliders)
    assert clean["tightness"] == 0.0
    assert clean["aggression"] == 1.0


@pytest.mark.parametrize(
    "sliders, message",
    [
        ("loose", "must be an object"),
        ({key: 0.5 for key in SLIDER_KEYS[1:]}, "missing sliders: tightness"),
        (dict(SLIDERS, luck=0.5), "unknown sliders: luck"),
        (dict(SLIDERS, bluff=1.5), "bluff must be"),
        (dict(SLIDERS, bluff=True), "bluff must be"),
    ],
)
def test_bad_sliders(sliders, message):
    with pytest.raises(ValidationError, match=message):
        validate_sliders(sliders)


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"bots": ONE_BOT}, "bots must be"),
        ({"bots": ONE_BOT * 7}, "bots must be"),
        ({"bots": [{"id": "", "sliders": SLIDERS}] * 2}, "non-empty string id"),
        ({"bots": ONE_BOT * 2}, "unique"),
        ({"hands": 0}, "hands"),
        ({"hands": 10001}, "hands"),
        ({"seed": "7"}, "seed"),
        ({"starting_stack": -5}, "starting_stack"),
        ({"big_blind": 15}, "big_blind"),
        ({"big_blind": 2000}, "cannot exceed"),
        ({"history_sample": 11}, "history_sample"),
    ],
)
def test_bad_requests(overrides, message):
    with pytest.raises(ValidationError, match=message):
        validate_play_request(body(**overrides))


def test_body_must_be_object():
    with pytest.raises(ValidationError, match="JSON object"):
        validate_play_request(None)
