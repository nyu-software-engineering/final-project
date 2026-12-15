"""Database helpers for the game API"""

import os
from functools import lru_cache

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

GAMES = "games"


@lru_cache(
    maxsize=1
)  # Prevents the application from creating new clients when requesting the same URI
def get_client(uri):
    """Create the MongoDB client once and reuse it"""
    return MongoClient(uri)


def get_db():
    """Return the database named in MONGO_URI (defaults to local Mongo)"""
    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/farmgame")
    return get_client(uri).get_default_database("farmgame")


def _to_object_id(game_id):
    """Turn an id string into an ObjectId, or return None if it isn't valid"""
    try:
        return ObjectId(game_id)
    except (InvalidId, TypeError):
        return None


def create_game(state):
    """Save a new game and return its id as a string"""
    return str(get_db()[GAMES].insert_one(dict(state)).inserted_id)


def get_game(game_id):
    """Return the saved game state, or None if the id is unknown or invalid"""
    object_id = _to_object_id(game_id)
    if object_id is None:
        return None
    doc = get_db()[GAMES].find_one({"_id": object_id})
    if doc is not None:
        del doc["_id"]
    return doc


def save_game(game_id, state):
    """Replace a saved game with its new state. Returns True if it existed"""
    object_id = _to_object_id(game_id)
    if object_id is None:
        return False
    result = get_db()[GAMES].replace_one({"_id": object_id}, state)
    return result.matched_count == 1


def top_scores(limit=10):
    """Return the best finished games that have initials, best score first

    Ties go to the game that was started first (ObjectIds count upward)
    """
    query = {"status": "finished", "player": {"$ne": None}}
    cursor = get_db()[GAMES].find(query).sort([("score", -1), ("_id", 1)]).limit(limit)
    return [{"player": doc["player"], "score": doc["score"]} for doc in cursor]
