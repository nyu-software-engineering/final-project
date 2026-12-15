# for displaying the results

"""Generate movie recommendation results for Popcorn."""

from app.movies import get_movie


def get_singleplayer_result(state):
    """Return the winning movie and results of a singleplayer game."""

    # validate first that the game is done obv
    if not state["completed"]:
        raise ValueError("Game is not completed")

    winner_id = state["winner_id"]

    # find seths function for getting the movie info
    winner = get_movie(winner_id)

    if winner is None:
        raise ValueError("Winning movie not found")

    return {
        "winner": winner,
        "rounds_completed": state["rounds_completed"],
        "movies_considered": len(state["eliminated_ids"]) + 1,
        "eliminated_ids": state["eliminated_ids"].copy(),
    }
