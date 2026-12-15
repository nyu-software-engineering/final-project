"""Tests for reachable platforms and fair obstacle placement."""

import math

import pytest

from generator import (
    GRAVITY,
    JUMP_SAFETY_MARGIN,
    JUMP_SPEED,
    WALK_SPEED,
    _check_reachability,
    _collision_edges,
    generate_level,
)


@pytest.mark.parametrize("seed", range(100))
def test_platforms_are_reachable(seed):
    """Every adjacent platform should be within jump range."""
    platforms = generate_level(seed)["platforms"]

    for current, following in zip(platforms, platforms[1:]):
        _, right_edge = _collision_edges(current)
        left_edge, _ = _collision_edges(following)

        gap = left_edge - right_edge
        height_change = following["y"] - current["y"]

        flight_time = (
            JUMP_SPEED + math.sqrt(JUMP_SPEED**2 + 2 * GRAVITY * height_change)
        ) / GRAVITY

        max_distance = WALK_SPEED * flight_time

        assert gap <= max_distance - JUMP_SAFETY_MARGIN


@pytest.mark.parametrize("seed", range(100))
def test_hazards_have_safe_placement(seed):
    """Hazards must stay near the center of middle platforms."""
    level = generate_level(seed)
    platforms = level["platforms"]
    hazards = level["hazards"]

    assert len(hazards) == 2

    used_platforms = set()

    for hazard in hazards:
        matching = [
            index
            for index in range(1, len(platforms) - 1)
            if abs(hazard["x"] - platforms[index]["x"]) <= 25
            and hazard["y"]
            == platforms[index]["y"] - platforms[index]["h"] / 2 - hazard["h"] / 2
        ]

        assert len(matching) == 1
        used_platforms.add(matching[0])

    assert len(used_platforms) == 2


def test_impossible_gap_is_rejected():
    """The reachability validator must reject excessive gaps."""
    platforms = [
        {"x": 200, "y": 510, "w": 400},
        {"x": 800, "y": 510, "w": 400},
    ]

    with pytest.raises(ValueError, match="not safely reachable"):
        _check_reachability(platforms)


def test_finish_is_on_last_platform():
    """The finish position must be reachable on the last platform."""
    level = generate_level(42)
    last_platform = level["platforms"][-1]

    left, right = _collision_edges(last_platform)

    assert left < level["finish_x"] < right
