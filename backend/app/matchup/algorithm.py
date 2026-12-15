"""Winner-stays movie matchup algorithm for Popcorn."""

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

    # just get the first 21 movies so that we can have the 20 rounds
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
