from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from engine.presets import PRESETS
from engine.validate import ValidationError, validate_play_request


def create_app():
    app = Flask(__name__)

    @app.errorhandler(HTTPException)
    def http_error(err):
        return jsonify(error=err.name.lower()), err.code

    @app.errorhandler(Exception)
    def server_error(err):
        app.logger.exception("unhandled error")
        return jsonify(error="internal error"), 500

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/presets")
    def presets():
        return jsonify(presets=list(PRESETS))

    @app.post("/play")
    def play():
        try:
            req = validate_play_request(request.get_json(silent=True))
        except ValidationError as err:
            return jsonify(error=str(err)), 400
        results = [{"bot_id": bot["id"], "net_chips": 0, "hands_won": 0} for bot in req["bots"]]
        return jsonify(seed=req["seed"], hands_played=req["hands"], results=results, histories=[])

    return app


app = create_app()