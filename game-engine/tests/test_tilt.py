import pytest

from engine.tilt import WINDOW, tilt_level, tilted_sliders
from engine.validate import SLIDER_KEYS


def sliders(**changes):
    base = {key: 0.5 for key in SLIDER_KEYS}
    base.update(changes)
    return base


def test_no_hands_means_no_tilt():
    assert tilt_level([], 1000) == 0.0


def test_winning_means_no_tilt():
    assert tilt_level([200, -50, 100], 1000) == 0.0


def test_tilt_grows_with_losses():
    assert tilt_level([-250, 50, -300], 1000) == 0.5


def test_tilt_caps_at_one():
    assert tilt_level([-1000, -1000], 1000) == 1.0


def test_only_recent_hands_count():
    old_losses = [-1000] * 5
    assert tilt_level(old_losses + [0] * WINDOW, 1000) == 0.0


def test_calm_bot_is_unchanged():
    calm = sliders(tilt=0.0)
    assert tilted_sliders(calm, [-1000], 1000) == calm


def test_no_losses_leaves_sliders_alone():
    bot = sliders(tilt=1.0)
    assert tilted_sliders(bot, [100], 1000) == bot


def test_tilted_bot_loosens_up():
    bot = sliders(tilt=1.0)
    tilted = tilted_sliders(bot, [-500], 1000)
    assert tilted["tightness"] == pytest.approx(0.3)
    assert tilted["aggression"] == pytest.approx(0.6)
    assert tilted["bluff"] == pytest.approx(0.6)
    assert tilted["position"] == 0.5


def test_tilt_stays_in_range():
    bot = sliders(tilt=1.0, tightness=0.1, aggression=0.95, bluff=0.95)
    tilted = tilted_sliders(bot, [-2000], 1000)
    assert tilted["tightness"] == 0.0
    assert tilted["aggression"] == 1.0
    assert tilted["bluff"] == 1.0


def test_original_sliders_not_changed():
    bot = sliders(tilt=1.0)
    tilted_sliders(bot, [-500], 1000)
    assert bot["tightness"] == 0.5
