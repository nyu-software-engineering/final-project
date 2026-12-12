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


def lateness(view):
    seats = view["num_players"]
    return ((view["seats_after_button"] - 1) % seats) / (seats - 1)


def position_discount(view, sliders):
    return 0.15 * sliders["position"] * lateness(view)


def decide(view, sliders, rng, trials=50):
    options = view["options"]
    strength = hand_strength(view, rng, trials)
    edge = position_discount(view, sliders)
    need = 0.0
    if not options["can_check"]:
        need = max(continue_line(view, sliders) - edge, 0.0)
    line = max(raise_line(sliders) - edge, need)
    if options["can_raise"] and strength >= line:
        raise_to = raise_size(view, sliders)
        return "raise", raise_to, f"strength {strength:.2f} over raise line {line:.2f}, raising to {raise_to}"
    if options["can_check"]:
        return "check", 0, f"strength {strength:.2f} under raise line {line:.2f}, checking"
    if strength >= need:
        return "call", 0, f"strength {strength:.2f} worth the price {need:.2f}, calling"
    return "fold", 0, f"strength {strength:.2f} under {need:.2f}, folding"