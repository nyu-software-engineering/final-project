import os
from datetime import datetime, timezone
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from slugs import make_slug

def get_db():
    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
    name = os.environ.get("MONGO_DBNAME", "chorecal")
    client = MongoClient(uri)
    return client[name]

def create_household(db, name):
    # slug has to be unique so we can't have two households with the same one
    db.households.create_index("slug", unique=True)
    # try a few times in case the random ending is already taken. kinda brittle but realistically it's not happening that 7 random gens are the same
    for i in range(7):
        slug = make_slug(name)
        household = {
            "slug": slug,
            "name": name,
            "created_at": datetime.now(timezone.utc),
        }
        try:
            db.households.insert_one(household)
            return household
        except DuplicateKeyError:
            continue
    raise Exception("couldn't make a unique slug, try again")

def get_household(db, slug):
    return db.households.find_one({"slug": slug})

def add_roommate(db, household_id, name, free_days):
    roommate = {
        "household_id": household_id,
        "name": name,
        "free_days": free_days,
    }
    db.roommates.insert_one(roommate)
    return roommate

def list_roommates(db, household_id):
    # returns this household's roommates in the order they were added
    return list(db.roommates.find({"household_id": household_id}))