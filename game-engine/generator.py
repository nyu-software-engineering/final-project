"""Deterministic procedural level generation for Monkey Mayhem."""

import random

WORLD_WIDTH = 2600
PLATFORM_HEIGHT = 60
RULES_VERSION = "1"


def generate_level(seed: int) -> dict:
    """Generate a reproducible layout of five platforms."""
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

        # Leave a conservative jumpable gap.
        gap = rng.randint(45, 65)
        next_left += width + gap

    first_platform = platforms[0]
    last_platform = platforms[-1]

    return {
        "rules_version": RULES_VERSION,
        "level_id": f"level-{RULES_VERSION}-{seed}",
        "seed": seed,
        "width": WORLD_WIDTH,
        "finish_x": (last_platform["x"] + last_platform["w"] // 2 - 55),
        "spawn": {
            "x": 100,
            "y": first_platform["y"] - PLATFORM_HEIGHT // 2 - 24,
        },
        "platforms": platforms,
        "hazards": [],
        "bananas": [],
    }
