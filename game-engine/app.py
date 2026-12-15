"""Monkey Mayhem procedural game engine."""

from flask import Flask, jsonify


def create_app():
    """Create the game engine Flask application."""
    flask_app = Flask(__name__)

    @flask_app.get("/health")
    def health():
        """Report whether the engine is running."""
        return (
            jsonify(
                {
                    "status": "ok",
                    "service": "game-engine",
                }
            ),
            200,
        )

    return flask_app


app = create_app()
