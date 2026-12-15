"""Deterministic and reachable level generation for Monkey Mayhem."""

import math
import random

WORLD_WIDTH = 2600
PLATFORM_HEIGHT = 60
RULES_VERSION = "1"

# Current Phaser gameplay physics.
GRAVITY = 800
JUMP_SPEED = 400
WALK_SPEED = 150
JUMP_SAFETY_MARGIN = 15

HAZARD_WIDTH = 28
HAZARD_HEIGHT = 30
BANANA_SIZE = 28


def _collision_edges(platform: dict) -> tuple[float, float]:
    """Calculate the platform's actual Phaser collision boundaries."""
    collision_width = platform["w"] * 0.94 - 32
    half_width = collision_width / 2

    return (
        platform["x"] - half_width,
        platform["x"] + half_width,
    )


def _check_reachability(platforms: list[dict]) -> None:
    """Check each platform gap against the monkey's jump physics."""
    for current, following in zip(platforms, platforms[1:]):
        _, current_right = _collision_edges(current)
        following_left, _ = _collision_edges(following)

        gap = following_left - current_right

        # Positive height change means the following platform is lower.
        height_change = following["y"] - current["y"]

        flight_time = (
            JUMP_SPEED + math.sqrt(JUMP_SPEED**2 + 2 * GRAVITY * height_change)
        ) / GRAVITY

        reachable_distance = WALK_SPEED * flight_time

        if gap > reachable_distance - JUMP_SAFETY_MARGIN:
            raise ValueError("Generated platform gap is not safely reachable.")


def _generate_hazards(rng: random.Random, platforms: list[dict]) -> list[dict]:
    """Place obstacles away from initial landing and final finish areas."""
    hazards = []

    # Choose two of the three middle platforms.
    selected = sorted(rng.sample(range(1, len(platforms) - 1), k=2))

    for number, index in enumerate(selected, start=1):
        platform = platforms[index]

        hazards.append(
            {
                "id": f"hazard-{number}",
                "x": platform["x"] + rng.randint(-25, 25),
                "y": platform["y"] - PLATFORM_HEIGHT // 2 - HAZARD_HEIGHT // 2,
                "w": HAZARD_WIDTH,
                "h": HAZARD_HEIGHT,
            }
        )

    return hazards


def _generate_bananas(rng: random.Random, platforms: list[dict]) -> list[dict]:
    """Place two reachable bananas in safe areas of each platform."""
    bananas = []

    for platform_index, platform in enumerate(platforms, start=1):
        for banana_index, direction in enumerate((-1, 1), start=1):
            # Place bananas on opposite sides of the platform center.
            # Obstacles occupy the center area, so these positions
            # provide separation from hazards and platform edges.
            offset = direction * (platform["w"] // 4)
            jitter = rng.randint(-10, 10)

            bananas.append(
                {
                    "id": f"banana-{platform_index}-{banana_index}",
                    "x": platform["x"] + offset + jitter,
                    "y": platform["y"] - PLATFORM_HEIGHT // 2 - 24,
                    "w": BANANA_SIZE,
                    "h": BANANA_SIZE,
                }
            )

    return bananas


def generate_level(seed: int) -> dict:
    """Generate a reproducible level with reachable platforms and hazards."""
    if (
        isinstance(seed, bool)
        or not isinstance(seed, int)
        or not -(2**63) <= seed < 2**63
    ):
        raise ValueError("Seed must be a signed 64-bit integer.")

    rng = random.Random(seed)
    platforms = []
    next_left = 30

    for index in range(5):
        width = rng.randint(425, 440)
        y = rng.choice([490, 500, 510])

        platforms.append(
            {
                "id": f"platform-{index + 1}",
                "x": next_left + width // 2,
                "y": y,
                "w": width,
                "h": PLATFORM_HEIGHT,
            }
        )

        gap = rng.randint(45, 65)
        next_left += width + gap

    _check_reachability(platforms)

    hazards = _generate_hazards(rng, platforms)
    bananas = _generate_bananas(rng, platforms)

    first_platform = platforms[0]
    last_platform = platforms[-1]

    return {
        "rules_version": RULES_VERSION,
        "level_id": f"level-{RULES_VERSION}-{seed}",
        "seed": seed,
        "width": WORLD_WIDTH,
        "finish_x": last_platform["x"] + last_platform["w"] // 2 - 55,
        "spawn": {
            "x": 100,
            "y": first_platform["y"] - PLATFORM_HEIGHT // 2 - 24,
        },
        "platforms": platforms,
        "hazards": hazards,
        "bananas": bananas,
    }
