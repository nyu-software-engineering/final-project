"""Page routes for the frontend."""

from flask import Blueprint, jsonify, render_template

bp = Blueprint("pages", __name__)


@bp.get("/health")
def health():
    """Liveness check used by Docker and deployment."""
    return jsonify(status="ok")


@bp.get("/")
def home():
    """Landing page where the user picks a mode."""
    return render_template("home.html")
