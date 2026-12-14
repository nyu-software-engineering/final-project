from flask import Flask, jsonify, request

from scheduler import assign
from validation import validate_assign_request


def create_app():
    app = Flask(__name__)

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"})

    @app.route("/assign", methods=["POST"])
    def assign_route():
        data = request.get_json(silent=True)
        if data is None:
            return jsonify({"error": "request body must be valid JSON"}), 400
        try:
            validate_assign_request(data)
        except ValueError as err:
            return jsonify({"error": str(err)}), 400
        return jsonify(assign(data["roommates"], data["chores"]))

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5001)
