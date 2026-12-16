"""Play one this-or-that game. Shared by singleplayer and multiplayer.

This file only knows about a single player's game state (from Jade's
``initialize_game``), not about rooms or sessions, so both modes can use it:

    state = new_game(movie_ids)                 # when the game starts
    view = matchup_view(state)                  # "what are my two movies?"
    state = play(state, movie_id, round_number) # "I picked this one"

Save the returned ``state`` wherever your mode keeps it (multiplayer keeps
one per player in the room; singleplayer can keep one per solo session).
``play`` never changes the state you pass in; it returns a new one.
"""

import copy

from app.matchup.algorithm import get_current_matchup, initialize_game, record_choice
from app.movies import get_movies


class GameplayError(Exception):
    """A pick that can't be recorded; ``status`` is the HTTP status code."""

    status = 400


class InvalidChoice(GameplayError):
    """The picked movie isn't one of the two being shown."""


class StaleRound(GameplayError):
    """The pick was for a round that's already been played (e.g. a double-click)."""

    status = 409


class GameOver(GameplayError):
    """This player has already finished all their rounds."""

    status = 409


def new_game(movie_ids):
    """Start a game from a list of movie ids using Jade's algorithm."""
    return initialize_game([{"tmdb_id": movie_id} for movie_id in movie_ids])


def matchup_view(state):
    """Return what the this-or-that page needs to show for this state.

    ``movies`` holds full movie details (title, poster_url, release_year,
    rating, overview, ...) for the two movies, or is empty once finished.
    """
    movie_ids = get_current_matchup(state)
    movies = get_movies(movie_ids) if movie_ids else []
    return {
        "round": min(state["rounds_completed"] + 1, state["total_rounds"]),
        "rounds_completed": state["rounds_completed"],
        "total_rounds": state["total_rounds"],
        "completed": state["completed"],
        "movies": movies,
    }


def play(state, movie_id, round_number):
    """Record a pick and return the new state.

    ``round_number`` is the round the player was looking at when they picked.
    It stops a double-click from counting as a pick in the next round too.
    """
    if state["completed"]:
        raise GameOver("You've already finished all your rounds")

    try:
        movie_id = int(movie_id)
        round_number = int(round_number)
    except (TypeError, ValueError) as error:
        raise InvalidChoice("Pick one of the two movies") from error

    if round_number != state["rounds_completed"] + 1:
        raise StaleRound("That round was already played")
    if movie_id not in get_current_matchup(state):
        raise InvalidChoice("Pick one of the two movies")

    return record_choice(copy.deepcopy(state), movie_id)
