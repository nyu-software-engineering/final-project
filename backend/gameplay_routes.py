"""Expose the game engine to authenticated players without accepting awards."""

from collections.abc import Callable
from dataclasses import asdict
from uuid import UUID

from flask import Blueprint, g, jsonify, request
from pymongo.errors import PyMongoError

from .game_engine import DeadlineStore, OpenRound, PlayerGame, Receipt, RoundConflict
from .session_repository import SessionConflict, SessionRepository


def _response(result: OpenRound | Receipt):
    fields = asdict(result)
    if isinstance(result, OpenRound):
        fields["deadline"] = result.deadline.isoformat()
        return jsonify(kind="round", **fields)
    return jsonify(kind="receipt", **fields)


def create_gameplay_blueprint(
    repository: SessionRepository,
    deadlines: DeadlineStore,
    current_user_id: Callable[[], str | None],
) -> Blueprint:
    """Bind each request to its verified player and the shared stores."""
    routes = Blueprint("gameplay", __name__, url_prefix="/api/sessions")

    @routes.before_request
    def authenticate():
        player = current_user_id()
        if not isinstance(player, str) or not player.strip():
            return jsonify(error="Authentication required"), 401
        if request.args:
            return jsonify(error="Query parameters are not accepted"), 400
        g.game_player = player
        return None

    @routes.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "private, no-store"
        return response

    def game(session_id):
        return PlayerGame(str(UUID(session_id)), g.game_player, repository, deadlines)

    @routes.post("/<session_id>/rounds/<number>/open")
    def open_round(session_id, number):
        if request.get_json(silent=True) != {} or not number.isdecimal():
            return (
                jsonify(error="Expected a round number and an empty JSON object"),
                400,
            )
        return _response(game(session_id).open_round(int(number)))

    @routes.post("/<session_id>/answers")
    def submit_answer(session_id):
        # The engine checks the exact payload and handles replay before scoring.
        return _response(game(session_id).submit(request.get_json(silent=True)))

    @routes.errorhandler(RoundConflict)
    def conflict(_error):
        return jsonify(error="Round out of sequence"), 409

    @routes.errorhandler(SessionConflict)
    @routes.errorhandler(PyMongoError)
    @routes.errorhandler(RuntimeError)
    def unavailable(_error):
        return jsonify(error="Game temporarily unavailable. Retry this turn."), 503

    @routes.errorhandler(LookupError)
    def missing(_error):
        return jsonify(error="Session not found"), 404

    @routes.errorhandler(ValueError)
    def invalid(_error):
        return jsonify(error="Invalid gameplay request"), 400

    return routes
