import os
from pymongo import MongoClient
from flask import Flask
from builder import bp as builder_bp
from results import bp

db = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"))[
    os.environ.get("MONGO_DBNAME", "poker_arena")
]
app = Flask(__name__)
app.config.update(TESTING=False, DB=db)
app.register_blueprint(bp)
app.register_blueprint(builder_bp)
print("Server is up!")
