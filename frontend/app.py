"""Serve the four-layer Digital Descent preview."""

from flask import Flask, render_template

app = Flask(__name__)


@app.get("/")
def hardware():
    """Start a fresh game in the Hardware layer at zero meters."""
    return render_template("game.html", depth=0)


@app.get("/login")
def login():
    """Display the system entrance preview without collecting credentials."""
    return render_template("login.html")


@app.get("/leaderboard")
def leaderboard():
    """Show the rankings loaded from the sessions API."""
    return render_template("leaderboard.html")


@app.get("/player-stats")
def player_stats():
    """Show player stats and history from the sessions API."""
    return render_template("player_stats.html")
