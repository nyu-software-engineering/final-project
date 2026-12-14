"""Serve the four-layer Digital Descent preview."""

from flask import Flask, render_template

app = Flask(__name__)


@app.get("/")
def hardware():
    """Start a fresh game in the Hardware layer at zero meters."""
    return render_template("game.html", depth=0)
