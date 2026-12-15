"""Winner-stays movie matchup algorithm for Popcorn."""

# Single player mode
# the idea is that we get 20 movies from the genre that the host chooses
# then we display it to the player
# then the player chooses best out of 2
# and the movie chosen stays and gets voted on the next ones
# so if a movie isn't voted on, it gets removed from the pool of options completely

# CONSTANT VARIABLES
TOTAL_ROUNDS = 20


def initialize_game(movies, total_rounds=TOTAL_ROUNDS):
    """We have to initialize the games"""

    if total_rounds < 1:
        raise ValueError("At least one round is required")

    # steps
    # lets get the movies from seths list first
    movie_ids = list(dict.fromkeys(movie["tmdb_id"] for movie in movies))

    # just get the first 21 movies so that we can have the 20 rounds
    movie_ids = movie_ids[: total_rounds + 1]

    return {
        "winner_id": movie_ids[0],
        "challenger_id": movie_ids[1],
        "remaining_ids": movie_ids[2:],
        "eliminated_ids": [],
        "rounds_completed": 0,
        "total_rounds": total_rounds,
        "completed": False,
    }


# your session manager will need to use this risha
def get_current_matchup(state):
    """Return the two movies in the current round."""

    if state["completed"]:
        return None

    return [
        state["winner_id"],
        state["challenger_id"],
    ]


# now the actual algorithm for single player
def record_choice(state, selected_movie_id):
    """Record the player's choice and then go to the next round."""

    # Make sure the game is still going
    if state["completed"]:
        raise ValueError("Game is already completed")

    winner = state["winner_id"]
    challenger = state["challenger_id"]

    # Figure out which movie lost
    if selected_movie_id == winner:
        loser = challenger
    else:
        loser = winner

    # store the winner
    state["winner_id"] = selected_movie_id

    # we have to store the movies that weren't chosen too, so that we don't show it
    state["eliminated_ids"].append(loser)

    # we also have to keep track of how many rounds we are already at
    # can increment a counter, but must check when it's at TOTAL_ROUNDS
    state["rounds_completed"] += 1

    # Check if we have reached the final round
    if state["rounds_completed"] == state["total_rounds"]:
        state["completed"] = True
        state["challenger_id"] = None
    else:
        # get the next movie
        state["challenger_id"] = state["remaining_ids"].pop(0)

    return state
