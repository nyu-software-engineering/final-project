from pathlib import Path

import mongomock
import pytest
from flask import Flask

from builder import bp as builder_bp
from results import bp as results_bp

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"


@pytest.fixture
def db():
    return mongomock.MongoClient()["poker_arena"]


@pytest.fixture
def client(db):
    app = Flask(__name__, template_folder=str(TEMPLATES))
    app.config.update(TESTING=True, DB=db)
    app.register_blueprint(results_bp)
    app.register_blueprint(builder_bp)
    return app.test_client()
