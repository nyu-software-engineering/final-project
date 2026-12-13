from engine.tilt import WINDOW, tilt_level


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