"""Unit tests for deck and Blackjack logic."""

from blackjack import (
    calculate_total,
    create_deck,
    hit,
    stand,
    start_blackjack,
)


def test_create_deck():
    """Deck should contain 52 unique cards."""
    deck = create_deck()
    assert len(deck) == 52
    unique_cards = {(c["rank"], c["suit"]) for c in deck}
    assert len(unique_cards) == 52


def test_calculate_total_with_aces():
    """Aces should count as 11 unless the hand would bust."""
    assert (
        calculate_total(
            [{"rank": "A", "suit": "Spades"}, {"rank": "K", "suit": "Hearts"}]
        )
        == 21
    )
    assert (
        calculate_total(
            [
                {"rank": "A", "suit": "Spades"},
                {"rank": "9", "suit": "Hearts"},
                {"rank": "5", "suit": "Clubs"},
            ]
        )
        == 15
    )
    assert (
        calculate_total(
            [{"rank": "A", "suit": "Spades"}, {"rank": "A", "suit": "Hearts"}]
        )
        == 12
    )


def test_start_blackjack():
    """Starting a game deals 2 cards each and leaves 48 in the deck."""
    state = start_blackjack()
    assert len(state["player_hand"]) == 2
    assert len(state["dealer_hand"]) == 2
    assert len(state["deck"]) == 48


def test_hit_bust():
    """Hitting past 21 should set status to loss."""
    state = {
        "deck": [{"rank": "10", "suit": "Spades"}],
        "player_hand": [
            {"rank": "10", "suit": "Hearts"},
            {"rank": "8", "suit": "Clubs"},
        ],
        "dealer_hand": [
            {"rank": "7", "suit": "Diamonds"},
            {"rank": "9", "suit": "Spades"},
        ],
        "player_total": 18,
        "dealer_total": 16,
        "status": "playing",
    }
    updated = hit(state)
    assert updated["player_total"] == 28
    assert updated["status"] == "loss"


def test_stand_outcomes():
    """Standing resolves dealer draws and determines win, loss, or push."""
    base_state = {
        "deck": [{"rank": "10", "suit": "Clubs"}],
        "player_hand": [
            {"rank": "10", "suit": "Hearts"},
            {"rank": "9", "suit": "Clubs"},
        ],
        "dealer_hand": [
            {"rank": "10", "suit": "Diamonds"},
            {"rank": "6", "suit": "Spades"},
        ],
        "player_total": 19,
        "dealer_total": 16,
        "status": "playing",
    }
    res = stand(base_state)
    assert res["dealer_total"] == 26
    assert res["status"] == "win"

    push_state = {
        "deck": [],
        "player_hand": [
            {"rank": "10", "suit": "Hearts"},
            {"rank": "8", "suit": "Clubs"},
        ],
        "dealer_hand": [
            {"rank": "10", "suit": "Diamonds"},
            {"rank": "8", "suit": "Spades"},
        ],
        "player_total": 18,
        "dealer_total": 18,
        "status": "playing",
    }
    assert stand(push_state)["status"] == "push"
