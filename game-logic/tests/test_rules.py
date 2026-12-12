"""Tests for the game rules"""

import copy
import pytest

import config
import rules
from rules import GameError


# Helper function so you don't have to continuously build new states
# **changes allows for packing extra args into a dict
def state_with(plot=None, row=0, col=0, **changes):
    """Build a new game, then change one plot and/or top-level fields"""
    state = rules.new_game()
    state.update(changes)  # .update() modifies the dict in place
    if plot is not None:
        state["plots"][row][col].update(plot)
    return state


def test_new_game_starting_values():
    """A new game starts with the values from config"""
    state = rules.new_game()
    assert state["day"] == 1
    assert state["energy"] == config.START_ENERGY
    assert state["max_energy"] == config.START_ENERGY
    assert state["coins"] == config.START_COINS
    assert state["score"] == config.START_SCORE
    assert state["status"] == "active"
    assert state["player"] is None


def test_new_game_grid_is_empty():
    """The starting grid is the right size, with no crops or bugs"""
    plots = rules.new_game()["plots"]
    assert len(plots) == config.GRID_START
    for row in plots:
        assert len(row) == config.GRID_START
        for plot in row:
            assert plot == {"crop": None, "bug": False}


def test_new_game_plots_are_independent():
    """Changing one plot saves the change, but doesn't change the others"""
    plots = rules.new_game()["plots"]
    plots[0][0]["crop"] = 1
    assert plots[0][0]["crop"] == 1
    assert plots[0][0]["bug"] is False
    assert plots[0][1]["crop"] is None
    assert plots[1][0]["crop"] is None


def test_plant_success():
    """Planting starts a crop at growth 0 and spends energy and coins"""
    state = state_with()
    new_state = rules.plant(state, 1, 2)
    assert new_state["plots"][1][2]["crop"] == 0
    assert new_state["energy"] == state["energy"] - config.PLANT_ENERGY
    assert new_state["coins"] == state["coins"] - config.PLANT_COINS


def test_plant_does_not_change_the_original_state():
    """Actions return a new state and leave the old one alone"""
    state = state_with()
    before = copy.deepcopy(state)
    rules.plant(state, 0, 0)
    assert state == before


def test_plant_on_previously_planted_plot():
    """A plot with a crop can't be planted again, even a new crop at 0"""
    state = state_with({"crop": 0})
    with pytest.raises(GameError, match="already has a crop"):
        rules.plant(state, 0, 0)


def test_plant_on_plot_with_bug():
    """A bug has to be swatted before planting"""
    state = state_with({"bug": True})
    with pytest.raises(GameError, match="Swat the bug"):
        rules.plant(state, 0, 0)


def test_plant_without_energy():
    """Planting needs energy"""
    state = state_with(energy=config.PLANT_ENERGY - 1)
    with pytest.raises(GameError, match="Not enough energy"):
        rules.plant(state, 0, 0)


def test_plant_without_coins():
    """Planting needs coins"""
    state = state_with(coins=config.PLANT_COINS - 1)
    with pytest.raises(GameError, match="Not enough coins"):
        rules.plant(state, 0, 0)


def test_harvest_success():
    """Harvesting a ripe crop clears the plot and pays out coins and score"""
    state = state_with({"crop": config.RIPE_GROWTH})
    new_state = rules.harvest(state, 0, 0)
    assert new_state["plots"][0][0]["crop"] is None
    assert new_state["energy"] == state["energy"] - config.HARVEST_ENERGY
    assert new_state["coins"] == state["coins"] + config.HARVEST_COINS
    assert new_state["score"] == state["score"] + config.HARVEST_SCORE


def test_harvest_ripe_crop_with_bug():
    """A bug stops a harvest"""
    state = state_with({"crop": config.RIPE_GROWTH, "bug": True})
    with pytest.raises(GameError, match="Swat the bug"):
        rules.harvest(state, 0, 0)


def test_harvest_unripe_crop():
    """A crop that hasn't reached full growth can't be harvested"""
    state = state_with({"crop": config.RIPE_GROWTH - 1})
    with pytest.raises(GameError, match="isn't ripe"):
        rules.harvest(state, 0, 0)


def test_harvest_empty_plot():
    """There's nothing to harvest on an empty plot"""
    with pytest.raises(GameError, match="nothing to harvest"):
        rules.harvest(state_with(), 0, 0)


def test_harvest_without_energy():
    """Harvesting needs energy"""
    state = state_with({"crop": config.RIPE_GROWTH}, energy=0)
    with pytest.raises(GameError, match="Not enough energy"):
        rules.harvest(state, 0, 0)


def test_swat_success():
    """Swatting removes the bug, keeps the crop, adds score, and costs only energy"""
    state = state_with({"crop": 2, "bug": True}, coins=0)
    new_state = rules.swat(state, 0, 0)
    assert new_state["plots"][0][0] == {"crop": 2, "bug": False}
    assert new_state["energy"] == state["energy"] - config.SWAT_ENERGY
    assert new_state["coins"] == 0
    assert new_state["score"] == state["score"] + config.SWAT_SCORE


def test_swat_plot_without_bug():
    """There's nothing to swat on a clean plot"""
    with pytest.raises(GameError, match="no bug"):
        rules.swat(state_with(), 0, 0)


def test_swat_without_energy():
    """Swatting needs energy"""
    state = state_with({"bug": True}, energy=0)
    with pytest.raises(GameError, match="Not enough energy"):
        rules.swat(state, 0, 0)


@pytest.mark.parametrize("rolls, expected", [
    ((0.5, 0.9), 0),
    ((0.1, 0.9), 1),
    ((0.9, 0.1), 1),
    ((0.1, 0.2), 2),
])
def test_end_day_spawns_bugs_from_day_three(monkeypatch, rolls, expected):
    """Each successful roll adds a bug to a different plot."""
    monkeypatch.setattr(rules.random, "random", iter(rolls).__next__)
    day_two = rules.end_day(rules.new_game())
    day_three = rules.end_day(day_two)

    assert not any(plot["bug"] for row in day_two["plots"] for plot in row)
    assert sum(plot["bug"] for row in day_three["plots"] for plot in row) == expected


def test_spawn_bugs_stops_when_field_is_full(monkeypatch):
    """Two successful rolls can fill the last planted plot only once."""
    state = state_with(day=3)
    for row in state["plots"]:
        for plot in row:
            plot["bug"] = True
    state["plots"][0][0] = {"crop": 2, "bug": False}
    monkeypatch.setattr(rules.random, "random", lambda: 0.0)

    rules._spawn_bugs(state)
    assert state["plots"][0][0] == {"crop": 2, "bug": True}


# Tests shared by all actions
ACTIONS = [rules.plant, rules.harvest, rules.swat]


@pytest.mark.parametrize("action", ACTIONS)
def test_actions_rejected_when_season_is_over(action):
    """Nothing can be done once the game is finished."""
    state = state_with(status="finished")
    with pytest.raises(GameError, match="season is over"):
        action(state, 0, 0)


@pytest.mark.parametrize("action", ACTIONS)
def test_actions_rejected_outside_the_field(action):
    """Positions off the grid are rejected"""
    with pytest.raises(GameError, match="outside the field"):
        action(state_with(), -1, 0)


@pytest.mark.parametrize("action", ACTIONS)
def test_actions_reject_non_integer_positions(action):
    """Positions must be whole numbers"""
    with pytest.raises(GameError, match="whole numbers"):
        action(state_with(), "0", 0)


def test_failed_action_changes_nothing():
    """A rejected action doesn't spend anything"""
    state = state_with(energy=0)
    before = copy.deepcopy(state)
    with pytest.raises(GameError):
        rules.plant(state, 0, 0)
    assert state == before


def test_bug_waits_until_crop_is_ripe(monkeypatch):
    monkeypatch.setattr(config, "BUG_SPAWN_CHANCE", 0)
    monkeypatch.setattr(config, "SPREAD_CHANCE", 0)
    state = state_with({"crop": config.RIPE_GROWTH - 1, "bug": True}, day=3)
    ripe = rules.end_day(state)
    eaten = rules.end_day(ripe)
    assert ripe["plots"][0][0]["crop"] == config.RIPE_GROWTH
    assert ripe["score"] == state["score"]
    assert eaten["plots"][0][0] == {"crop": None, "bug": True}
    assert eaten["score"] == ripe["score"] - config.EAT_PENALTY


def test_bug_spreads_once_without_immediate_damage(monkeypatch):
    monkeypatch.setattr(config, "BUG_SPAWN_CHANCE", 0)
    monkeypatch.setattr(config, "SPREAD_CHANCE", 1)
    state = state_with({"bug": True}, day=3)
    state["plots"][0][1]["crop"] = config.RIPE_GROWTH
    state["plots"][1][0]["crop"] = config.RIPE_GROWTH
    result = rules.end_day(state)
    plots = result["plots"]
    assert sum(plot["bug"] for row in plots for plot in row) == 2
    assert plots[0][1]["bug"] or plots[1][0]["bug"]
    assert result["score"] == state["score"]


@pytest.mark.parametrize("direction", [(1, 0), (0, 1)])
def test_end_day_ignores_spread_beyond_bottom_right(monkeypatch, direction):
    state = rules.new_game()
    state["plots"][-1][-1]["bug"] = True
    monkeypatch.setattr(rules.random, "random", lambda: 0.0)
    monkeypatch.setattr(rules.random, "choice", lambda choices: direction)
    result = rules.end_day(state)
    assert result["day"] == 2
    assert sum(plot["bug"] for row in result["plots"] for plot in row) == 1
