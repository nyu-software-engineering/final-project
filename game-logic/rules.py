"""Game rules as plain functions, Python only

Every action takes the game state (a dict) and returns a NEW state, leaving the
original untouched. Invalid actions raise GameError and change nothing

State layout (one game):
    player, day, energy, max_energy, coins, score, status ("active"/"finished"),
    plots: a 2D list indexed [row][col] of {"crop": None or 0,1,2,3, "bug": bool}
"""

import copy
import random

import config

DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # Up, down, left, right


class GameError(Exception):
    """Raised when an action isn't allowed. This becomes a 400 to routes"""


def _check_active(state):
    """Raise GameError if the season is already over"""
    if state["status"] != "active":
        raise GameError("The season is over")


def _get_plot(state, row, col):
    """Return the plot at (row, col), or raise GameError if it isn't valid"""
    plots = state["plots"]
    if not isinstance(row, int) or not isinstance(col, int):
        raise GameError("Plot position must be whole numbers")
    if not 0 <= row < len(plots) or not 0 <= col < len(plots[0]):
        raise GameError("That plot is outside the field")
    return plots[row][col]


def _check_energy(state, cost):
    """Raise GameError if the player can't pay the energy cost"""
    if state["energy"] < cost:
        raise GameError("Not enough energy")


def _check_coins(state, cost):
    """Raise GameError if the player can't pay the energy cost"""
    if state["coins"] < cost:
        raise GameError("Not enough coins")


def _update_crops(state):
    """Grow, eat, or rot each crop

    Ripe + bug: eaten (score penalty). Ripe, no bug: rots
    Unripe + bug: no growth. Unripe, no bug: grows one stage
    """
    for row in state["plots"]:
        for plot in row:
            if plot["crop"] is None:
                continue
            if plot["crop"] >= config.RIPE_GROWTH:
                if plot["bug"]:
                    state["score"] = max(0, state["score"] - config.EAT_PENALTY)
                plot["crop"] = None
            elif not plot["bug"]:
                plot["crop"] += 1


def _spread_bugs(state, rng):
    """Give each bug a chance to spread to one random orthogonal neighbor"""
    plots = state["plots"]

    # Collect bug plots today, so only existing ones can spread
    bugs = []
    for row, plots_row in enumerate(plots):
        for col, plot in enumerate(plots_row):
            if plot["bug"]:
                bugs.append((row, col))

    # Go through bug plots, run the spread chance, and randomly pick a direction
    # If invalid it just won't spread, it won't reroll, might want to change this
    for row, col in bugs:
        if rng.random() < config.SPREAD_CHANCE:
            d_row, d_col = rng.choice(DIRECTIONS)
            new_row, new_col = row + d_row, col + d_col
            if 0 <= new_row < len(plots) and 0 <= new_col < len(plots[new_row]):
                plots[new_row][new_col]["bug"] = True


def _spawn_bug(state, rng):
    """Add a bug on a random bug-free plot once the game is far enough along"""
    if state["day"] < config.BUGS_START_AFTER_DAY:
        return

    free = []
    for row, plots_row in enumerate(state["plots"]):
        for col, plot in enumerate(plots_row):
            if not plot["bug"]:
                free.append((row, col))

    if free:
        row, col = rng.choice(free)
        state["plots"][row][col]["bug"] = True


def new_game():
    """Return a fresh game state"""
    return {
        "player": None,  # 3-letter initials, only entered when the season ends
        "day": 1,
        "energy": config.START_ENERGY,
        "max_energy": config.START_ENERGY,
        "coins": config.START_COINS,
        "score": config.START_SCORE,
        "status": "active",
        # Nested for loops create the rows then cols of the plot grid, initialized to starting vars
        # _ is a throwaway variable, as you don't need to track the index of the loop at all
        "plots": [
            [{"crop": None, "bug": False} for _ in range(config.GRID_START)]
            for _ in range(config.GRID_START)
        ],
    }


def plant(state, row, col):
    """Plant a crop (growth 0) on an empty plot with no bug"""
    _check_active(state)
    plot = _get_plot(state, row, col)
    if plot["crop"] is not None:
        raise GameError("That plot already has a crop")
    if plot["bug"]:
        raise GameError("Swat the bug before planting")
    _check_energy(state, config.PLANT_ENERGY)
    _check_coins(state, config.PLANT_COINS)

    # Can't mutate state, otherwise it'll raise a GameError halfway through
    # Shallow copies have nested plot values stay as shared references, so we want a deep copy
    new_state = copy.deepcopy(state)
    new_state["energy"] -= config.PLANT_ENERGY
    new_state["coins"] -= config.PLANT_COINS
    new_state["plots"][row][col]["crop"] = 0
    return new_state


def harvest(state, row, col):
    """Harvest a ripe crop for coins and score. A bug on the plot stops this"""
    _check_active(state)
    plot = _get_plot(state, row, col)
    if plot["crop"] is None:
        raise GameError("There is nothing to harvest here")
    if plot["crop"] < config.RIPE_GROWTH:
        raise GameError("That crop isn't ripe yet")
    if plot["bug"] is True:
        raise GameError("Swat the bug before harvesting")
    _check_energy(state, config.HARVEST_ENERGY)

    # Can't mutate state, otherwise it'll raise a GameError halfway through
    # Shallow copies have nested plot values stay as shared references, so we want a deep copy
    new_state = copy.deepcopy(state)
    new_state["energy"] -= config.HARVEST_ENERGY
    new_state["coins"] += config.HARVEST_COINS
    new_state["score"] += config.HARVEST_SCORE
    new_state["plots"][row][col]["crop"] = None
    return new_state


def swat(state, row, col):
    """Remove the bug from a plot. Costs energy only, no coins"""
    _check_active(state)
    plot = _get_plot(state, row, col)
    if not plot["bug"]:
        raise GameError("There is no bug on that plot")
    _check_energy(state, config.SWAT_ENERGY)

    new_state = copy.deepcopy(state)
    new_state["energy"] -= config.SWAT_ENERGY
    new_state["score"] += config.SWAT_SCORE
    new_state["plots"][row][col]["bug"] = False
    return new_state


def end_day(state, rng=random):
    """Run the end-of-day steps, then start the next day with full energy

    `rng` is anything with random() and choice(), so tests can control chance
    """
    _check_active(state)
    new_state = copy.deepcopy(state)
    _update_crops(new_state)
    _spread_bugs(new_state, rng)
    _spawn_bug(new_state, rng)
    if new_state["day"] >= config.SEASON_DAYS:
        new_state["status"] = "finished"
        return new_state
    new_state["day"] += 1
    new_state["energy"] = new_state["max_energy"]
    return new_state


def upgrade_energy(state):
    """Buy more max energy. The price rises with each upgrade bought"""
    _check_active(state)
    bought = (state["max_energy"] - config.START_ENERGY) // config.ENERGY_UPGRADE_AMOUNT
    if state["max_energy"] >= config.MAX_ENERGY or bought >= len(
        config.ENERGY_UPGRADE_COSTS
    ):
        raise GameError("Energy is already at the maximum")
    cost = config.ENERGY_UPGRADE_COSTS[bought]
    if state["coins"] < cost:
        raise GameError("Not enough coins")

    new_state = copy.deepcopy(state)
    new_state["coins"] -= cost
    new_state["max_energy"] += config.ENERGY_UPGRADE_AMOUNT
    return new_state


def expand_field(state):
    """Grow the field by one row and one column of empty plots"""
    _check_active(state)
    size = len(state["plots"])
    if size >= config.GRID_MAX:
        raise GameError("The field is already at its maximum size")
    cost = config.EXPAND_COSTS[size + 1]
    if state["coins"] < cost:
        raise GameError("Not enough coins")

    new_state = copy.deepcopy(state)
    new_state["coins"] -= cost
    for row in new_state["plots"]:
        row.append({"crop": None, "bug": False})
    new_state["plots"].append([{"crop": None, "bug": False} for _ in range(size + 1)])
    return new_state


def submit_initials(state, initials):
    """Save the player's 3 initials once the season is over"""
    if state["status"] != "finished":
        raise GameError("The season isn't over yet")
    if state["player"] is not None:
        raise GameError("Initials have already been submitted")
    if not (
        isinstance(initials, str)
        and len(initials) == 3
        and initials.isascii()  # Refuses accent marks
        and initials.isalpha()
    ):
        raise GameError("Initials must be exactly 3 letters")

    new_state = copy.deepcopy(state)
    new_state["player"] = initials.upper()
    return new_state
