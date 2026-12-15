from flask import Flask, jsonify, request
from gcal import build_gcal_link
from validation import validate_links_request


def create_app():
    app = Flask(__name__)

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.route("/links", methods=["POST"])
    def links():
        data = request.get_json(silent=True)

        try:
            validate_links_request(data)
        except ValueError as err:
            return jsonify({"error": str(err)}), 400

        assignments = data["assignments"]
        edit_url = data["edit_url"]

        result = {}

        for assignment in assignments:
            person = assignment["person"]

            link = build_gcal_link(
                assignment["chore"],
                assignment["day"],
                assignment["start_date"],
                assignment["end_date"],
                edit_url,
            )

            if person not in result:
                result[person] = []

            result[person].append({
                "chore": assignment["chore"],
                "day": assignment["day"],
                "url": link,
            })

        return jsonify({"links": result})

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5002)
