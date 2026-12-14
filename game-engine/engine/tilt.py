WINDOW = 10
MAX_SHIFT = 0.4


def tilt_level(recent_nets, starting_stack):
    lost = -sum(recent_nets[-WINDOW:])
    return min(max(lost / starting_stack, 0.0), 1.0)


def tilted_sliders(sliders, recent_nets, starting_stack):
    shift = MAX_SHIFT * sliders["tilt"] * tilt_level(recent_nets, starting_stack)
    if not shift:
        return sliders
    adjusted = dict(sliders)
    adjusted["tightness"] = max(sliders["tightness"] - shift, 0.0)
    adjusted["aggression"] = min(sliders["aggression"] + shift / 2, 1.0)
    adjusted["bluff"] = min(sliders["bluff"] + shift / 2, 1.0)
    return adjusted
