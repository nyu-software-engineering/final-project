"""Game API: load a saved game, apply one rule from rules.py, save it, return it

A rejected action (rules.GameError) becomes a 400 with the reason,
and an unknown game or route becomes a 404. Both come back as JSON
"""

from flask import Flask, jsonify, abort, request

import config
import rules
from database import create_game, get_game, save_game, top_scores

app = Flask(__name__)

ACTIONS = {"plant": rules.plant, "harvest": rules.harvest, "swat": rules.swat}
UPGRADES = {"energy": rules.upgrade_energy, "field": rules.expand_field}


@app.errorhandler(rules.GameError)
def handle_game_error(error):
    """Turn a rejected action into a 400 that explains why"""
    return jsonify(error=str(error)), 400


@app.errorhandler(404)
def handle_not_found(_error):
    """Return JSON instead of an HTML page for unknown games and routes"""
    return jsonify(error="Not found"), 404


def load_game(game_id):
    """Return the saved game, or end the request with a 404"""
    state = get_game(game_id)
    if state is None:
        abort(404)
    return state


def save_and_respond(game_id, state):
    """Save the new state and return it as JSON"""
    save_game(game_id, state)
    return jsonify(id=game_id, **state)


def read_body():
    """Return the JSON body as a dict (empty if it's missing or not an object)"""
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def choose(options, kind):
    """Return the function for 'kind', or raise GameError if it isn't an option"""
    if not isinstance(kind, str) or kind not in options:
        raise rules.GameError("Unknown type")
    return options[kind]


@app.route("/games", methods=["POST"])
def start_game():
    """Create a new game"""
    state = rules.new_game()
    game_id = create_game(state)
    return jsonify(id=game_id, **state), 201


@app.route("/games/<game_id>")
def show_game(game_id):
    """Return one saved game"""
    return jsonify(id=game_id, **load_game(game_id))


@app.route("/games/<game_id>/action", methods=["POST"])
def do_action(game_id):
    """Plant, harvest, or swat one plot: {"type": "plant", "row": 0, "col": 1}"""
    state = load_game(game_id)
    body = read_body()
    action = choose(ACTIONS, body.get("type"))
    return save_and_respond(game_id, action(state, body.get("row"), body.get("col")))


@app.route("/games/<game_id>/end-day", methods=["POST"])
def end_day(game_id):
    """End the day (the last day ends the season)"""
    return save_and_respond(game_id, rules.end_day(load_game(game_id)))


@app.route("/games/<game_id>/upgrade", methods=["POST"])
def upgrade(game_id):
    """Buy an upgrade: {"type": "energy"} or {"type": "field"}"""
    state = load_game(game_id)
    buy = choose(UPGRADES, read_body().get("type"))
    return save_and_respond(game_id, buy(state))


@app.route("/games/<game_id>/initials", methods=["POST"])
def initials(game_id):
    """Save the player's initials once the season is over: {"initials": "ABC"}"""
    state = load_game(game_id)
    new_state = rules.submit_initials(state, read_body().get("initials"))
    return save_and_respond(game_id, new_state)


@app.route("/leaderboard")
def leaderboard():
    """Return the top scores."""
    return jsonify(scores=top_scores())


@app.route("/rules")
def show_rules():
    """Return every number from config.py"""
    return jsonify(
        {name: getattr(config, name) for name in dir(config) if name.isupper()}
    )


if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=5001)
