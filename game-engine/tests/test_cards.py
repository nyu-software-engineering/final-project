import random

import pytest

from engine.cards import Deck, full_deck, is_card, rank_value, suit_of


def test_full_deck_has_52_unique_cards():
    deck = full_deck()
    assert len(deck) == 52
    assert len(set(deck)) == 52
    assert all(is_card(card) for card in deck)


@pytest.mark.parametrize(
    "card, expected", [("2c", 2), ("Td", 10), ("Ks", 13), ("Ah", 14)]
)
def test_rank_value(card, expected):
    assert rank_value(card) == expected


def test_suit_of():
    assert suit_of("Qh") == "h"


@pytest.mark.parametrize("card", ["", "A", "1s", "Ax", "as", "Ahh", 14, None])
def test_is_card_rejects_bad_values(card):
    assert not is_card(card)


def test_same_seed_deals_same_order():
    assert Deck(random.Random(1)).deal(52) == Deck(random.Random(1)).deal(52)


def test_different_seeds_deal_different_order():
    assert Deck(random.Random(1)).deal(52) != Deck(random.Random(2)).deal(52)


def test_deal_removes_cards():
    deck = Deck(random.Random(0))
    hand = deck.deal(2)
    assert len(deck) == 50
    assert not set(hand) & set(deck.cards)


def test_deal_too_many_raises():
    deck = Deck(random.Random(0))
    deck.deal(50)
    with pytest.raises(ValueError):
        deck.deal(3)


def test_exclude_known_cards():
    deck = Deck(random.Random(0), exclude=["As", "Kd"])
    assert len(deck) == 50
    assert "As" not in deck.cards
    assert "Kd" not in deck.cards
