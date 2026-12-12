from engine.equity import estimate_equity, preflop_strength


def hand_strength(view, rng, trials):
    if view["street"] == "preflop":
        return preflop_strength(view["hole_cards"])
    return estimate_equity(view["hole_cards"], view["board"], view["players_in"] - 1, rng, trials)


def continue_line(view, sliders):
    to_call = view["options"]["to_call"]
    if view["street"] == "preflop":
        pressure = min(to_call / (view["big_blind"] * 20), 1.0)
        return 0.2 + 0.4 * sliders["tightness"] + 0.3 * pressure
    pot_odds = to_call / (view["pot"] + to_call)
    return pot_odds + (sliders["tightness"] - 0.5) * 0.2

def raise_line(sliders):
    return 0.85 - 0.45 * sliders["aggression"]


def raise_size(view, sliders):
    options = view["options"]
    fraction = 0.33 + 0.9 * sliders["bet_size"]
    return min(options["max_raise_to"], options["min_raise_to"] + round(fraction * view["pot"]))