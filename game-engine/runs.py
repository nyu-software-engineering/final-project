"""Roguelike run state and stage progression for 1 in a Million."""

import uuid
from blackjack import hit, stand, start_blackjack

STAGES = [
    "coin_flip",
    "rps",
    "dice_roll",
    "blackjack",
    "roulette",
    "lucky_number",
]

ACTIVE_RUNS = {}


def start_run(player_name="Player"):
    """Create a new run starting at stage 0."""
    run_id = str(uuid.uuid4())
    run = {
        "run_id": run_id,
        "player_name": player_name,
        "stage_index": 0,
        "current_game": STAGES[0],
        "rounds_cleared": 0,
        "status": "active",
        "blackjack_state": None,
    }
    ACTIVE_RUNS[run_id] = run
    return run


def get_run(run_id):
    """Fetch an active or finished run by ID."""
    return ACTIVE_RUNS.get(run_id)


def advance_run(run_id, won):
    """Advance to the next stage on a win, or end the run on a loss."""
    run = ACTIVE_RUNS.get(run_id)
    if not run or run["status"] != "active":
        return run

    if not won:
        run["status"] = "lost"
        return run

    run["rounds_cleared"] += 1
    run["stage_index"] += 1

    if run["stage_index"] >= len(STAGES):
        run["status"] = "won"
        run["current_game"] = None
    else:
        run["current_game"] = STAGES[run["stage_index"]]
        if run["current_game"] == "blackjack":
            run["blackjack_state"] = start_blackjack()

    return run


def play_blackjack_action(run_id, action):
    """Handle 'hit' or 'stand' during the Blackjack stage of a run."""
    run = ACTIVE_RUNS.get(run_id)
    if not run or run["status"] != "active" or run["current_game"] != "blackjack":
        return None

    if not run["blackjack_state"]:
        run["blackjack_state"] = start_blackjack()

    state = run["blackjack_state"]
    if action == "hit":
        state = hit(state)
    elif action == "stand":
        state = stand(state)

    run["blackjack_state"] = state

    if state["status"] in ("win", "blackjack"):
        run["blackjack_state"] = None
        return advance_run(run_id, won=True)
    if state["status"] == "loss":
        return advance_run(run_id, won=False)
    if state["status"] == "push":
        run["blackjack_state"] = start_blackjack()

    return run
