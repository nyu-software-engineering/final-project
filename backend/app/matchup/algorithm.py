# Single player mode 
# the idea is that we get 20 movies from the genre that the host chooses
# then we display it to the player
# then the player chooses best out of 2
# and the movie chosen stays and gets voted on the next ones 
# so if a movie isn't voted on, it gets removed from the pool of options completely 

#CONSTANT VARIABLES
TOTAL_ROUNDS = 20


def initialize_game(movies, total_rounds=TOTAL_ROUNDS):
    """We have to initialize the games"""

    if total_rounds < 1:
        raise ValueError("At least one round is required")

    # steps
    # lets get the movies from seths list first
    movie_ids = list(
        dict.fromkeys(movie["tmdb_id"] for movie in movies)
    )

    # 20 comparisons require 21 unique movies.
    if len(movie_ids) < total_rounds + 1:
        raise ValueError("Not enough unique movies")

    movie_ids = movie_ids[:total_rounds + 1]

    return {
        "winner_id": movie_ids[0],
        "challenger_id": movie_ids[1],
        "remaining_ids": movie_ids[2:],
        "eliminated_ids": [],
        "rounds_completed": 0,
        "total_rounds": total_rounds,
        "completed": False,
    }


def get_current_matchup(state):
    """Return the two movie IDs in the current matchup."""

    if state["completed"]:
        return None

    return [
        state["winner_id"],
        state["challenger_id"],
    ]


def record_choice(state, selected_movie_id):
    """Process the player's selection and advance the game."""

    if state["completed"]:
        raise ValueError("Game is already completed")

    winner = state["winner_id"]
    challenger = state["challenger_id"]

    # Ensure the selected movie is part of the current matchup.
    if selected_movie_id not in (winner, challenger):
        raise ValueError("Selected movie is not in the matchup")

    # Determine which movie was rejected.
    if selected_movie_id == winner:
        loser = challenger
    else:
        loser = winner

    # Eliminate the rejected movie.
    state["eliminated_ids"].append(loser)

    # Keep the selected movie.
    state["winner_id"] = selected_movie_id

    # Increment the round counter.
    state["rounds_completed"] += 1

    # Check whether the game is finished.
    if state["rounds_completed"] == state["total_rounds"]:
        state["completed"] = True
        state["challenger_id"] = None
    else:
        # Introduce the next unseen movie.
        state["challenger_id"] = state["remaining_ids"].pop(0)

    return state


def is_game_complete(state):
    """Return whether all game rounds are completed."""

    return state["completed"]
