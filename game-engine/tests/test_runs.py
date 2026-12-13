"""Unit tests for roguelike run tracking."""

from runs import STAGES, advance_run, get_run, play_blackjack_action, start_run


def test_start_and_get_run():
    """Starting a run initializes stage 0 and stores it."""
    run = start_run("Pranay")
    assert run["player_name"] == "Pranay"
    assert run["current_game"] == STAGES[0]
    assert run["status"] == "active"
    assert get_run(run["run_id"]) == run


def test_advance_win_and_loss():
    """Winning advances stages; losing ends the run immediately."""
    run = start_run("Tester")
    run_id = run["run_id"]

    advance_run(run_id, won=True)
    assert run["stage_index"] == 1
    assert run["current_game"] == STAGES[1]
    assert run["rounds_cleared"] == 1

    advance_run(run_id, won=False)
    assert run["status"] == "lost"
    assert run["rounds_cleared"] == 1


def test_complete_full_run():
    """Winning all stages sets run status to won."""
    run = start_run("Champion")
    run_id = run["run_id"]

    for _ in STAGES:
        advance_run(run_id, won=True)

    assert run["status"] == "won"
    assert run["rounds_cleared"] == len(STAGES)
    assert run["current_game"] is None


def test_blackjack_stage_integration():
    """Blackjack stage advances the run when player wins."""
    run = start_run("CardShark")
    run_id = run["run_id"]
    run["stage_index"] = STAGES.index("blackjack")
    run["current_game"] = "blackjack"
    run["blackjack_state"] = {
        "deck": [],
        "player_hand": [
            {"rank": "10", "suit": "Hearts"},
            {"rank": "K", "suit": "Clubs"},
        ],
        "dealer_hand": [
            {"rank": "10", "suit": "Diamonds"},
            {"rank": "7", "suit": "Spades"},
        ],
        "player_total": 20,
        "dealer_total": 17,
        "status": "playing",
    }

    updated = play_blackjack_action(run_id, "stand")
    assert updated["current_game"] == "roulette"
    assert updated["rounds_cleared"] == 1
