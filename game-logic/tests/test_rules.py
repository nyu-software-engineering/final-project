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


def count_bugs(plots):
    """Count the bugs on the whole grid"""
    return sum(plot["bug"] for row in plots for plot in row)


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


# Tests shared by all actions
ACTIONS = [rules.plant, rules.harvest, rules.swat]


@pytest.mark.parametrize("action", ACTIONS)
def test_actions_rejected_when_season_is_over(action):
    """Nothing can be done once the game is finished"""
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


# Crops are updated before bugs spread, and bugs only spawn from day 2, so none
# of these results depend on chance
@pytest.mark.parametrize(
    "crop, bug, expected_crop, expected_score",
    [
        (config.RIPE_GROWTH, True, None, 10 - config.EAT_PENALTY),  # eaten
        (1, True, 1, 10),  # a bug stops growth
        (config.RIPE_GROWTH, False, None, 10),  # rots
        (1, False, 2, 10),  # grows
        (None, False, None, 10),  # an empty plot stays empty
    ],
)
def test_end_day_crop_cases(crop, bug, expected_crop, expected_score):
    """Each crop and bug combination ends the day the way the rules say"""
    state = state_with({"crop": crop, "bug": bug}, score=10)
    new_state = rules.end_day(state)
    assert new_state["plots"][0][0]["crop"] == expected_crop
    assert new_state["score"] == expected_score


def test_end_day_score_never_goes_negative():
    """The eaten-crop penalty stops at 0"""
    state = state_with({"crop": config.RIPE_GROWTH, "bug": True}, score=2)
    assert rules.end_day(state)["score"] == 0


def test_end_day_starts_the_next_day_with_full_energy():
    """The day goes up and energy refills, without touching the old state"""
    state = state_with(energy=0, max_energy=10)
    new_state = rules.end_day(state)
    assert (new_state["day"], new_state["energy"]) == (2, 10)
    assert (state["day"], state["energy"]) == (1, 0)


def test_end_day_rejected_when_season_is_over():
    """A finished game can't advance"""
    with pytest.raises(GameError, match="season is over"):
        rules.end_day(state_with(status="finished"))


def test_bug_spreads_to_exactly_one_neighbor(monkeypatch):
    """With a sure spread, one bug in the middle becomes two, never three"""
    monkeypatch.setattr(config, "SPREAD_CHANCE", 1.0)
    state = state_with({"bug": True}, row=1, col=1)
    plots = rules.end_day(state)["plots"]
    assert plots[1][1]["bug"]
    assert count_bugs(plots) == 2


def test_bug_stays_put_when_the_roll_fails(monkeypatch):
    """With no chance to spread, the bug stays alone"""
    monkeypatch.setattr(config, "SPREAD_CHANCE", 0)
    state = state_with({"bug": True}, row=1, col=1)
    assert count_bugs(rules.end_day(state)["plots"]) == 1


@pytest.mark.parametrize("day, expected", [(1, 0), (2, 1), (5, 1)])
def test_new_bug_appears_from_day_two(day, expected):
    """No bug spawns on day 1, and one spawns each day after that"""
    state = state_with(day=day)
    assert count_bugs(rules.end_day(state)["plots"]) == expected


def test_upgrade_energy_raises_max_and_price_climbs():
    """Each energy upgrade adds max energy, and the second one costs more"""
    state = rules.upgrade_energy(state_with(coins=100))
    assert state["max_energy"] == config.START_ENERGY + config.ENERGY_UPGRADE_AMOUNT
    assert state["coins"] == 100 - config.ENERGY_UPGRADE_COSTS[0]

    state = rules.upgrade_energy(state)
    assert state["max_energy"] == (
        config.START_ENERGY + 2 * config.ENERGY_UPGRADE_AMOUNT
    )
    assert state["coins"] == (
        100 - config.ENERGY_UPGRADE_COSTS[0] - config.ENERGY_UPGRADE_COSTS[1]
    )


def test_upgrade_energy_rejected_at_the_cap():
    """Energy can't go past the maximum"""
    state = state_with(coins=1000, max_energy=config.MAX_ENERGY)
    with pytest.raises(GameError, match="maximum"):
        rules.upgrade_energy(state)


def test_expand_field_adds_a_row_and_column():
    """Expanding keeps existing plots and adds empty ones"""
    state = state_with(coins=100)
    state["plots"][0][0]["crop"] = 1
    new_state = rules.expand_field(state)
    size = config.GRID_START + 1
    assert len(new_state["plots"]) == size
    assert all(len(row) == size for row in new_state["plots"])
    assert new_state["plots"][0][0]["crop"] == 1
    assert new_state["plots"][size - 1][size - 1] == {"crop": None, "bug": False}
    assert new_state["coins"] == 100 - config.EXPAND_COSTS[size]


def test_expand_field_rejected_at_max_size():
    """The field can't grow past the maximum size"""
    state = state_with(coins=1000)
    for _ in range(config.GRID_MAX - config.GRID_START):
        state = rules.expand_field(state)
    with pytest.raises(GameError, match="maximum"):
        rules.expand_field(state)


UPGRADES = [rules.upgrade_energy, rules.expand_field]


@pytest.mark.parametrize("upgrade", UPGRADES)
def test_upgrades_need_enough_coins(upgrade):
    """Both upgrades are rejected when the player can't pay"""
    with pytest.raises(GameError, match="Not enough coins"):
        upgrade(state_with(coins=0))


@pytest.mark.parametrize("upgrade", UPGRADES)
def test_upgrades_rejected_when_season_is_over(upgrade):
    """Nothing can be bought after the season ends"""
    with pytest.raises(GameError, match="season is over"):
        upgrade(state_with(coins=1000, status="finished"))


def test_ending_the_last_day_finishes_the_game():
    """The last day ends the season, and the day count stays at the last day"""
    new_state = rules.end_day(state_with(day=config.SEASON_DAYS))
    assert new_state["status"] == "finished"
    assert new_state["day"] == config.SEASON_DAYS


def test_submit_initials_saves_them_in_capitals():
    """Initials are stored in capitals"""
    state = state_with(status="finished")
    assert rules.submit_initials(state, "abc")["player"] == "ABC"


@pytest.mark.parametrize("initials", ["AB", "ABCD", "A1C", "A C", "", None])
def test_submit_initials_must_be_three_letters(initials):
    """Anything other than exactly 3 letters is rejected"""
    with pytest.raises(GameError, match="3 letters"):
        rules.submit_initials(state_with(status="finished"), initials)


def test_submit_initials_only_on_a_finished_game():
    """Initials can't be saved while the season is still going"""
    with pytest.raises(GameError, match="isn't over"):
        rules.submit_initials(state_with(), "ABC")


def test_submit_initials_only_once():
    """Initials can't be changed after they're saved"""
    state = state_with(status="finished", player="ABC")
    with pytest.raises(GameError, match="already"):
        rules.submit_initials(state, "XYZ")


def test_new_game_plots_are_independent():
    """Changing one plot saves the change, but doesn't change the others"""
    plots = rules.new_game()["plots"]
    plots[0][0]["crop"] = 1
    assert plots[0][0]["crop"] == 1
    assert plots[0][0]["bug"] is False
    assert plots[0][1]["crop"] is None
    assert plots[1][0]["crop"] is None


def test_failed_action_changes_nothing():
    """A rejected action doesn't spend anything"""
    state = state_with(energy=0)
    before = copy.deepcopy(state)
    with pytest.raises(GameError):
        rules.plant(state, 0, 0)
    assert state == before


@pytest.mark.parametrize("direction", [(1, 0), (0, 1)])
def test_end_day_ignores_spread_beyond_bottom_right(monkeypatch, direction):
    """A bug that tries to spread off the grid stays on its plot."""
    state = rules.new_game()
    state["plots"][-1][-1]["bug"] = True
    monkeypatch.setattr(config, "SPREAD_CHANCE", 1.0)
    monkeypatch.setattr(rules.random, "choice", lambda choices: direction)
    result = rules.end_day(state)
    assert result["day"] == 2
    assert count_bugs(result["plots"]) == 1
    assert result["plots"][-1][-1]["bug"]
