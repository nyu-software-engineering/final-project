"""MongoDB connection and database indexes."""

from flask import current_app
from pymongo import MongoClient


def get_db():
    """Return the MongoDB database, reusing the existing connection."""
    app = current_app

    # Create a MongoDB client if one doesn't already exist
    if "mongo_client" not in app.extensions:
        app.extensions["mongo_client"] = MongoClient(
            app.config["MONGO_URI"],
            serverSelectionTimeoutMS=5000,
        )

    # Connect to the specified database
    database = app.extensions["mongo_client"][app.config["MONGO_DBNAME"]]

    # Initialize indexes once per application
    if not app.extensions.get("mongo_ready"):

        # Accounts: prevent duplicate usernames
        database.accounts.create_index("username_key", unique=True)

        # Tokens: automatically remove expired login tokens
        database.tokens.create_index("expires_at", expireAfterSeconds=0)

        # Movies: prevent duplicate IMDb entries
        database.movies.create_index("imdb_id", unique=True, sparse=True)

        # Sessions: ensure unique multiplayer join codes
        database.sessions.create_index("join_code", unique=True, sparse=True)

        # Sessions: efficiently find games a user participated in
        database.sessions.create_index("participants.account_id")

        # History: one record per user per movie
        database.history.create_index(
            [("account_id", 1), ("movie_id", 1)],
            unique=True,
        )

        app.extensions["mongo_ready"] = True

    return database
