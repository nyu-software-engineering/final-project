"""Web app serves the game pages. Game data comes from the game-logic API"""

import os
import secrets
import requests

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_bytes(32)
app.config["GAME_API_URL"] = os.environ.get("GAME_API_URL", "http://localhost:5001")


def api_get(path):
    """Retrieve data from the game API"""
    response = requests.get(
        f"{app.config['GAME_API_URL']}{path}",
        timeout=5,
    )
    response.raise_for_status()
    return response.json()


def api_post(path, body=None):
    """Send an action to the game API"""
    response = requests.post(
        f"{app.config['GAME_API_URL']}{path}",
        json=body,
        timeout=5,
    )
    response.raise_for_status()
    return response.json()


def create_game():
    """Create a saved game and store its ID in the session"""
    state = api_post("/games")
    session.clear()
    session["game_id"] = state["id"]
    return state


def current_game():
    """Retrieve the current saved game or create a new one"""
    game_id = session.get("game_id")
    if game_id:
        try:
            return api_get(f"/games/{game_id}")
        except requests.exceptions.HTTPError as error:
            if error.response is None or error.response.status_code != 404:
                raise
    return create_game()


@app.route("/")
def home():
    """Show the current farm, starting with empty plots."""
    state = current_game()
    config = api_get("/rules")
    return render_template("index.html", config=config, **state)


@app.post("/new-game")
def new_game():
    """Replace the current farm with a fresh game."""
    create_game()
    return redirect(url_for("home"), code=303)


@app.post("/plant/<int:row>/<int:col>")
def plant(row, col):
    """Apply one planting action to the player's farm."""
    return apply_action("action", {"type": "plant", "row": row, "col": col})


@app.post("/harvest/<int:row>/<int:col>")
def harvest(row, col):
    """Collect a ripe crop and its rewards."""
    return apply_action("action", {"type": "harvest", "row": row, "col": col})


@app.post("/swat/<int:row>/<int:col>")
def swat(row, col):
    """Remove a bug from the selected plot."""
    return apply_action("action", {"type": "swat", "row": row, "col": col})


@app.post("/upgrade/<kind>")
def upgrade(kind):
    """Buy an upgrade: 'energy' or 'field'"""
    return apply_action("upgrade", {"type": kind})


def apply_action(action, body=None):
    """Keep the current farm unchanged when an action fails."""
    game_id = session.get("game_id")
    if not game_id:
        return redirect(url_for("home"), code=303)
    try:
        api_post(f"/games/{game_id}/{action}", body)
    except requests.exceptions.HTTPError as error:
        if error.response is None or error.response.status_code != 400:
            raise
        flash(error.response.json()["error"])
    return redirect(url_for("home"), code=303)


@app.post("/end-day")
def end_day():
    """Advance the farm by one day. Ending the last day finishes the season"""
    return apply_action("end-day")


@app.post("/initials")
def submit_initials():
    """Submit the player's initials after the season ends"""
    return apply_action("initials", {"initials": request.form.get("initials", "")})


@app.errorhandler(requests.exceptions.RequestException)
def handle_api_error(_error):
    """Display an error when the game API is unavailable"""
    return "Unable to connect to the game service. Please try again later.", 503


@app.route("/leaderboard")
def leaderboard():
    """Display the top scores from the game API."""
    try:
        response = requests.get(
            f"{app.config['GAME_API_URL']}/leaderboard",
            timeout=5,
        )
        response.raise_for_status()
        scores = response.json()["scores"]
    except requests.exceptions.RequestException:
        return (
            render_template(
                "leaderboard.html",
                scores=[],
                error="Unable to load leaderboard. Please try again later.",
            ),
            503,
        )
    return render_template("leaderboard.html", scores=scores)


@app.route("/health")
def health():
    """Report that the service is up."""
    return jsonify(status="ok")


if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=5000)
