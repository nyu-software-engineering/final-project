"""Tests for deterministic procedural level generation."""

import pytest

from generator import generate_level


def test_same_seed_produces_same_level():
    """The same seed must reproduce exactly the same level."""
    first = generate_level(42)
    second = generate_level(42)

    assert first == second


def test_different_seeds_produce_different_layouts():
    """Different seeds should generate different platforms."""
    first = generate_level(42)
    second = generate_level(123)

    assert first["platforms"] != second["platforms"]


def test_level_structure():
    """Generated levels must contain the agreed basic fields."""
    level = generate_level(42)

    assert level["seed"] == 42
    assert level["rules_version"] == "1"
    assert isinstance(level["level_id"], str)
    assert level["width"] == 2600
    assert len(level["platforms"]) == 5
    assert isinstance(level["hazards"], list)
    assert isinstance(level["bananas"], list)


@pytest.mark.parametrize("seed", [0, 1, 42, 123, 999, 2**63 - 1])
def test_platforms_stay_inside_world(seed):
    """Platform geometry must remain within world boundaries."""
    level = generate_level(seed)

    for platform in level["platforms"]:
        assert platform["x"] - platform["w"] / 2 >= 0
        assert platform["x"] + platform["w"] / 2 <= level["width"]
        assert platform["w"] > 0
        assert platform["h"] > 0


@pytest.mark.parametrize(
    "seed",
    [True, 1.5, "42", None, 2**63, -(2**63) - 1],
)
def test_invalid_seeds_are_rejected(seed):
    """Only signed 64-bit integer seeds are accepted."""
    with pytest.raises(ValueError):
        generate_level(seed)


def test_many_seeds_stay_inside_world():
    """Check world boundaries across many generated levels."""
    for seed in range(1000):
        level = generate_level(seed)

        for platform in level["platforms"]:
            left = platform["x"] - platform["w"] / 2
            right = platform["x"] + platform["w"] / 2

            assert left >= 0
            assert right <= level["width"]
