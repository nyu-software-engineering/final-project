"""Monkey Mayhem procedural game engine."""

from flask import Flask, jsonify, request

from generator import generate_level


def create_app():
    """Create the game engine Flask application."""
    flask_app = Flask(__name__)

    @flask_app.get("/health")
    def health():
        """Report whether the engine is running."""
        return jsonify({"status": "ok", "service": "game-engine"}), 200

    @flask_app.get("/api/levels")
    def get_level():
        """Generate a deterministic level from a supplied seed."""
        raw_seed = request.args.get("seed")

        if raw_seed is None:
            return jsonify({"error": "Seed is required."}), 400

        try:
            seed = int(raw_seed)
            level = generate_level(seed)
        except ValueError:
            return jsonify({"error": "Seed must be a signed 64-bit integer."}), 400

        return jsonify(level), 200

    return flask_app


app = create_app()
