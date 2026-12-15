"""Player-facing session endpoints. Only backend services write awards."""

from collections.abc import Callable
from dataclasses import asdict
from uuid import UUID

from flask import Blueprint, g, jsonify, request, url_for

from .game_sessions import SessionState, create_session
from .session_repository import SessionRepository


def _public_state(state: SessionState) -> dict:
    """Expose game progress without the owner's account identifier."""
    return {
        "session_id": state.session_id,
        "status": state.status,
        "total_score": state.total_score,
        "completed_turns": state.completed_turns,
        "turns": [asdict(turn) for turn in state.turns],
        "started_at": state.started_at.isoformat(),
        "completed_at": state.completed_at.isoformat() if state.completed_at else None,
    }


def create_session_blueprint(
    repository: SessionRepository, current_user_id: Callable[[], str | None]
) -> Blueprint:
    """Inject a repository and a request-time identity from trusted auth."""
    routes = Blueprint("sessions", __name__, url_prefix="/api/sessions")

    @routes.before_request
    def require_player():
        user_id = current_user_id()
        if not isinstance(user_id, str) or not user_id.strip():
            return jsonify(error="Authentication required"), 401
        g.session_player_id = user_id
        if request.args or (
            request.get_data()
            and not (
                request.method == "POST"
                and request.is_json
                and request.get_json(silent=True) == {}
            )
        ):
            return jsonify(error="No request fields are accepted"), 400
        return None

    @routes.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "private, no-store"
        return response

    @routes.post("")
    def start_game():
        state = create_session(g.session_player_id)
        repository.save_new(state)
        response = jsonify(_public_state(state))
        response.headers["Location"] = url_for(".get_game", session_id=state.session_id)
        return response, 201

    @routes.get("/history")
    def history():
        """List the signed-in player's completed games."""
        return jsonify(repository.history(g.session_player_id))

    @routes.get("/stats")
    def stats():
        """Return the signed-in player's completed game statistics."""
        return jsonify(repository.stats(g.session_player_id))

    @routes.get("/leaderboard")
    def leaderboard():
        return jsonify(repository.leaderboard())

    @routes.get("/<session_id>")
    def get_game(session_id):
        try:
            parsed = UUID(session_id)
        except ValueError:
            return jsonify(error="Invalid session ID"), 400
        player = g.session_player_id
        state = repository.get_session(str(parsed), owner_id=player)
        if state is None or state.user_id != player:
            return jsonify(error="Session not found"), 404
        return jsonify(_public_state(state))

    return routes
