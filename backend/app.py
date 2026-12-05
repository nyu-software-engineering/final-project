import os

from flask import Flask
from pymongo import MongoClient
from pymongo.errors import PyMongoError

app = Flask(__name__)
mongo = MongoClient(
    os.getenv("MONGO_URI", "mongodb://localhost:27017/"),
    serverSelectionTimeoutMS=2000,
    timeoutMS=2500,
    connect=False,
)


@app.get("/health")
def health():
    try:
        mongo.admin.command("ping")
    except PyMongoError:
        return {"status": "unavailable", "dependency": "mongodb"}, 503

    return {"status": "ok"}
