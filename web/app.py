import os
from pymongo import MongoClient
from flask import Flask
from jinja2 import DictLoader
from results import bp

db = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))[
    os.environ.get("MONGO_DBNAME", "poker_arena")
]
app = Flask(__name__)
app.config.update(TESTING=False, DB=db)
app.jinja_loader = DictLoader(
    {"base.html": "{% block title %}{% endblock %}{% block content %}{% endblock %}"}
)
app.register_blueprint(bp)
print("Server is up!")
