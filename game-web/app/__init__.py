import os

from flask import Flask, current_app
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from werkzeug.middleware.proxy_fix import ProxyFix

from app import leaderboard, login, lounges, players, shop, story_run

MONGO_TIMEOUT_MS = 2000
AREAS = (login, players, story_run, shop, leaderboard, lounges)


def create_app(config=None):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.update(config or read_settings())
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    app.add_url_rule("/health", view_func=check_health)
    for area in AREAS:
        app.register_blueprint(area.blueprint)

    return app


def read_settings():
    return {
        "SECRET_KEY": os.environ["SECRET_KEY"],
        "MONGO_CLIENT": MongoClient(
            os.environ["MONGO_URI"], serverSelectionTimeoutMS=MONGO_TIMEOUT_MS
        ),
    }


def check_health():
    try:
        current_app.config["MONGO_CLIENT"].admin.command("ping")
    except PyMongoError:
        return {"status": "database unreachable"}, 503

    return {"status": "ok"}
