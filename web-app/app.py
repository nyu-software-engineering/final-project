"""Web app serves the game pages. Game data comes from the game-logic API"""

import importlib
import os
import secrets
import sys
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, session, url_for

# Share the pure game rules with the standalone web server.
GAME_LOGIC = Path(__file__).resolve().parents[1] / "game-logic"
sys.path.insert(0, str(GAME_LOGIC))
try:
    rules = importlib.import_module("rules")
finally:
    sys.path.pop(0)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_bytes(32)
app.config.from_pyfile(str(GAME_LOGIC / "config.py"))
app.config["GAME_API_URL"] = os.environ.get("GAME_API_URL", "http://localhost:5001")


@app.route("/")
def home():
    """Show the current farm, starting with empty plots."""
    if "plots" not in session:
        for key, value in rules.new_game().items():
            session.setdefault(key, value)
    return render_template("index.html", **dict(session))


@app.post("/new-game")
def new_game():
    """Replace the current farm with a fresh game."""
    session.clear()
    session.update(rules.new_game())
    return redirect(url_for("home"), code=303)


@app.post("/plant/<int:row>/<int:col>")
def plant(row, col):
    """Apply one planting action to the player's farm."""
    return apply_action(rules.plant, row, col)


@app.post("/harvest/<int:row>/<int:col>")
def harvest(row, col):
    """Collect a ripe crop and its rewards."""
    return apply_action(rules.harvest, row, col)


@app.post("/swat/<int:row>/<int:col>")
def swat(row, col):
    """Remove a bug from the selected plot."""
    return apply_action(rules.swat, row, col)


def apply_action(action, row, col):
    """Keep the current farm unchanged when an action fails."""
    state = dict(session) if "plots" in session else rules.new_game()
    try:
        session.update(action(state, row, col))
    except rules.GameError as error:
        flash(str(error))
    return redirect(url_for("home"), code=303)


@app.post("/end-day")
def end_day():
    """Advance the farm by one day. Ending the last day finishes the season"""
    state = dict(session) if "plots" in session else {**rules.new_game(), **session}
    try:
        session.update(rules.end_day(state))
    except rules.GameError as error:
        flash(str(error))
    return redirect(url_for("home"), code=303)


@app.route("/leaderboard")
def leaderboard():
    """Display the leaderboard with sample scores."""
    scores = [
        {"player": "ABC", "score": 350},
        {"player": "CAT", "score": 420},
        {"player": "IVY", "score": 290},
        {"player": "CRB", "score": 240},
        {"player": "BUG", "score": 180},
    ]

    scores = sorted(scores, key=lambda entry: entry["score"], reverse=True)[:10]

    return render_template("leaderboard.html", scores=scores)


@app.route("/health")
def health():
    """Report that the service is up."""
    return jsonify(status="ok")


if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=5000)
