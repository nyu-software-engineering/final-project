SLIDER_KEYS = (
    "tightness",
    "aggression",
    "bluff",
    "bet_size",
    "stubbornness",
    "tilt",
    "position",
    "adapt",
)
MIN_BOTS = 2
MAX_BOTS = 6
MAX_HANDS = 10000


class ValidationError(ValueError):
    pass


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_sliders(sliders):
    if not isinstance(sliders, dict):
        raise ValidationError("sliders must be an object")
    missing = [key for key in SLIDER_KEYS if key not in sliders]
    if missing:
        raise ValidationError(f"missing sliders: {', '.join(missing)}")
    extra = sorted(set(sliders) - set(SLIDER_KEYS))
    if extra:
        raise ValidationError(f"unknown sliders: {', '.join(extra)}")
    for key in SLIDER_KEYS:
        value = sliders[key]
        if not _is_number(value) or not 0 <= value <= 1:
            raise ValidationError(f"{key} must be a number between 0 and 1")
    return {key: float(sliders[key]) for key in SLIDER_KEYS}


def validate_play_request(body):
    if not isinstance(body, dict):
        raise ValidationError("request body must be a JSON object")

    bots = body.get("bots")
    if not isinstance(bots, list) or not MIN_BOTS <= len(bots) <= MAX_BOTS:
        raise ValidationError(f"bots must be a list of {MIN_BOTS}-{MAX_BOTS} bots")
    clean_bots = []
    for bot in bots:
        if (
            not isinstance(bot, dict)
            or not isinstance(bot.get("id"), str)
            or not bot["id"]
        ):
            raise ValidationError("each bot needs a non-empty string id")
        clean_bots.append(
            {"id": bot["id"], "sliders": validate_sliders(bot.get("sliders"))}
        )
    if len({bot["id"] for bot in clean_bots}) != len(clean_bots):
        raise ValidationError("bot ids must be unique")

    hands = body.get("hands")
    if not _is_int(hands) or not 1 <= hands <= MAX_HANDS:
        raise ValidationError(f"hands must be an integer from 1 to {MAX_HANDS}")

    seed = body.get("seed")
    if not _is_int(seed):
        raise ValidationError("seed must be an integer")

    starting_stack = body.get("starting_stack", 1000)
    if not _is_int(starting_stack) or starting_stack <= 0:
        raise ValidationError("starting_stack must be a positive integer")

    big_blind = body.get("big_blind", 20)
    if not _is_int(big_blind) or big_blind <= 0 or big_blind % 2:
        raise ValidationError("big_blind must be a positive even integer")
    if big_blind > starting_stack:
        raise ValidationError("big_blind cannot exceed starting_stack")

    history_sample = body.get("history_sample", 0)
    if not _is_int(history_sample) or not 0 <= history_sample <= hands:
        raise ValidationError("history_sample must be an integer from 0 to hands")

    return {
        "bots": clean_bots,
        "hands": hands,
        "seed": seed,
        "starting_stack": starting_stack,
        "big_blind": big_blind,
        "history_sample": history_sample,
    }
