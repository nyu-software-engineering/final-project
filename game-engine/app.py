# game engine using Flask
from flask import Flask, jsonify

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health():
    # testing the health endpoint
    return jsonify({"status": "good"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
