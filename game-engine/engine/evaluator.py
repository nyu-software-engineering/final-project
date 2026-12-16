from collections import Counter
from itertools import combinations

from engine.cards import rank_value, suit_of

HAND_NAMES = (
    "high card",
    "pair",
    "two pair",
    "three of a kind",
    "straight",
    "flush",
    "full house",
    "four of a kind",
    "straight flush",
)


def _straight_high(values):
    unique = sorted(set(values), reverse=True)
    if len(unique) != 5:
        return None
    if unique[0] - unique[4] == 4:
        return unique[0]
    if unique == [14, 5, 4, 3, 2]:
        return 5
    return None


def score_five(cards):
    values = sorted((rank_value(card) for card in cards), reverse=True)
    groups = sorted(
        Counter(values).items(), key=lambda item: (item[1], item[0]), reverse=True
    )
    ordered = [value for value, _ in groups]
    shape = [count for _, count in groups]
    flush = len({suit_of(card) for card in cards}) == 1
    straight = _straight_high(values)

    if straight and flush:
        return (8, straight)
    if shape == [4, 1]:
        return (7, *ordered)
    if shape == [3, 2]:
        return (6, *ordered)
    if flush:
        return (5, *values)
    if straight:
        return (4, straight)
    if shape == [3, 1, 1]:
        return (3, *ordered)
    if shape == [2, 2, 1]:
        return (2, *ordered)
    if shape == [2, 1, 1, 1]:
        return (1, *ordered)
    return (0, *values)


def best_hand(cards):
    if not 5 <= len(cards) <= 7:
        raise ValueError("need 5 to 7 cards")
    return max(score_five(combo) for combo in combinations(cards, 5))


def hand_name(score):
    return HAND_NAMES[score[0]]


def find_winners(hole_cards, board):
    scores = {bot_id: best_hand(hole + board) for bot_id, hole in hole_cards.items()}
    top = max(scores.values())
    return [bot_id for bot_id, score in scores.items() if score == top], top
