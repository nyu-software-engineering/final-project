"""Deck of cards and Blackjack game logic."""

import random

SUITS = ["Hearts", "Diamonds", "Clubs", "Spades"]
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]


def create_deck():
    """Create and shuffle a standard 52-card deck."""
    deck = [{"rank": rank, "suit": suit} for suit in SUITS for rank in RANKS]
    random.shuffle(deck)
    return deck


def calculate_total(hand):
    """Calculate the best Blackjack total for a hand, adjusting Aces from 11 to 1."""
    total = 0
    aces = 0

    for card in hand:
        rank = card["rank"]
        if rank in ["J", "Q", "K"]:
            total += 10
        elif rank == "A":
            total += 11
            aces += 1
        else:
            total += int(rank)

    while total > 21 and aces > 0:
        total -= 10
        aces -= 1

    return total


def start_blackjack():
    """Deal initial 2 cards each to player and dealer."""
    deck = create_deck()
    player_hand = [deck.pop(), deck.pop()]
    dealer_hand = [deck.pop(), deck.pop()]

    player_total = calculate_total(player_hand)
    status = "blackjack" if player_total == 21 else "playing"

    return {
        "deck": deck,
        "player_hand": player_hand,
        "dealer_hand": dealer_hand,
        "player_total": player_total,
        "dealer_total": calculate_total(dealer_hand),
        "status": status,
    }


def hit(game_state):
    """Draw one card for the player and check if they busted."""
    if game_state["status"] != "playing":
        return game_state

    game_state["player_hand"].append(game_state["deck"].pop())
    player_total = calculate_total(game_state["player_hand"])
    game_state["player_total"] = player_total

    if player_total > 21:
        game_state["status"] = "loss"

    return game_state


def stand(game_state):
    """Dealer draws until reaching at least 17, then decide the winner."""
    if game_state["status"] != "playing":
        return game_state

    while calculate_total(game_state["dealer_hand"]) < 17:
        game_state["dealer_hand"].append(game_state["deck"].pop())

    player_total = calculate_total(game_state["player_hand"])
    dealer_total = calculate_total(game_state["dealer_hand"])
    game_state["player_total"] = player_total
    game_state["dealer_total"] = dealer_total

    if dealer_total > 21 or player_total > dealer_total:
        game_state["status"] = "win"
    elif player_total < dealer_total:
        game_state["status"] = "loss"
    else:
        game_state["status"] = "push"

    return game_state
