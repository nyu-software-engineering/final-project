START_RATING = 1200
K_FACTOR = 32


def expected_score(rating, opponent_rating):
    """Return the chance, from 0 to 1, that a bot with `rating` beats one with `opponent_rating`."""
    return 1 / (1 + 10 ** ((opponent_rating - rating) / 400))


def match_score(net_chips):
    """Turn net chips into an Elo score: 1 for a win, 0 for a loss, 0.5 for a draw."""
    if net_chips > 0:
        return 1.0
    if net_chips < 0:
        return 0.0
    return 0.5


def update_ratings(rating_a, rating_b, net_chips_a):
    """Return the new (rating_a, rating_b) after a match, judged by bot a's net chips."""
    change = K_FACTOR * (match_score(net_chips_a) - expected_score(rating_a, rating_b))
    return rating_a + change, rating_b - change
