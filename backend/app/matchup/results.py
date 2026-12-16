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


def get_multiplayer_results(participants):
    """Return the unique winning movies from all participants."""

    # error validation, make sure that there are people in it
    if not participants:
        raise ValueError("No participants in the room")

    # they are playinc async check status
    if not all(player["finished"] for player in participants):
        raise ValueError("Not all participants have finished")

    # ok we have to track how to store the movies that have been chosen by all the players
    # this also lets us check for duplicates
    # bc i think we should show how many people voted for each thing instead of
    # displaying so many cards of the same movie
    candidates = {}

    for player in participants:
        winner_id = player["game_state"]["winner_id"]

        if winner_id not in candidates:
            movie = get_movie(winner_id)

            if movie is None:
                raise ValueError("Winning movie not found")

            candidates[winner_id] = {
                "movie": movie,
                "vote_count": 0,
                "selected_by": [],
            }

        # if multiple people chose the same movie, just increase the count
        # instead of displaying the same movie multiple times to the host
        candidates[winner_id]["vote_count"] += 1
        candidates[winner_id]["selected_by"].append(player["name"])

    return {
        "candidates": list(candidates.values()),
        "total_participants": len(participants),
    }


def select_multiplayer_winner(participants, selected_movie_id):
    """Return the final movie selected by the host."""

    # instead of reconciling things ourselves, we let the host take everybody's top choice
    # then the host chooses themselves, doesn't rank again.

    results = get_multiplayer_results(participants)

    for candidate in results["candidates"]:
        if candidate["movie"]["tmdb_id"] == selected_movie_id:
            return {
                "winner": candidate["movie"],
                "vote_count": candidate["vote_count"],
                "selected_by": candidate["selected_by"],
                "total_participants": results["total_participants"],
            }

    raise ValueError("Selected movie is not in the final candidates")
