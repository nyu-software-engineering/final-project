"""Tests for safe and deterministic banana placement."""

import pytest

from generator import _collision_edges, generate_level


@pytest.mark.parametrize("seed", range(100))
def test_ten_bananas_generated(seed):
    """Every level should contain ten unique bananas."""
    bananas = generate_level(seed)["bananas"]

    assert len(bananas) == 10
    assert len({banana["id"] for banana in bananas}) == 10


@pytest.mark.parametrize("seed", range(100))
def test_bananas_stay_on_platforms(seed):
    """Each banana must fit inside its platform collision area."""
    level = generate_level(seed)

    for platform_index, platform in enumerate(level["platforms"], start=1):
        left, right = _collision_edges(platform)

        for banana_index in (1, 2):
            banana_id = f"banana-{platform_index}-{banana_index}"
            banana = next(item for item in level["bananas"] if item["id"] == banana_id)

            assert banana["x"] - banana["w"] / 2 >= left
            assert banana["x"] + banana["w"] / 2 <= right

            # The banana should be at monkey-standing height.
            assert banana["y"] == platform["y"] - 54


@pytest.mark.parametrize("seed", range(100))
def test_bananas_do_not_overlap_hazards(seed):
    """Bananas must not intersect obstacle collision rectangles."""
    level = generate_level(seed)

    for banana in level["bananas"]:
        for hazard in level["hazards"]:
            overlap_x = abs(banana["x"] - hazard["x"]) < (banana["w"] + hazard["w"]) / 2
            overlap_y = abs(banana["y"] - hazard["y"]) < (banana["h"] + hazard["h"]) / 2

            assert not (overlap_x and overlap_y)


def test_banana_generation_is_deterministic():
    """The same seed must reproduce the same banana positions."""
    first = generate_level(42)
    second = generate_level(42)

    assert first["bananas"] == second["bananas"]
