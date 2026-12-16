RANKS = "23456789TJQKA"
SUITS = "shdc"
RANK_VALUES = {rank: value for value, rank in enumerate(RANKS, start=2)}


def full_deck():
    return [rank + suit for rank in RANKS for suit in SUITS]


def is_card(card):
    return (
        isinstance(card, str)
        and len(card) == 2
        and card[0] in RANKS
        and card[1] in SUITS
    )


def rank_value(card):
    return RANK_VALUES[card[0]]


def suit_of(card):
    return card[1]


class Deck:
    def __init__(self, rng, exclude=()):
        excluded = set(exclude)
        self.cards = [card for card in full_deck() if card not in excluded]
        rng.shuffle(self.cards)

    def deal(self, count=1):
        if count > len(self.cards):
            raise ValueError("not enough cards left in the deck")
        dealt = self.cards[:count]
        del self.cards[:count]
        return dealt

    def __len__(self):
        return len(self.cards)
