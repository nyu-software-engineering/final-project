import mongomock
import pytest
import db


def fake_db():
    return mongomock.MongoClient().chorecal

def test_create_household_saves_it():
    database = fake_db()
    household = db.create_household(database, "Apartment 4B")
    assert household["name"] == "Apartment 4B"
    assert household["slug"].startswith("apartment-4b-")
    assert database.households.count_documents({}) == 1


def test_get_household_finds_it():
    database = fake_db()
    household = db.create_household(database, "Apartment 4B")
    found = db.get_household(database, household["slug"])
    assert found["name"] == "Apartment 4B"

def test_get_household_missing_returns_none():
    database = fake_db()
    assert db.get_household(database, "nope-1234") is None

def test_retries_when_slug_is_taken(monkeypatch):
    database = fake_db()
    db.create_household(database, "first")
    taken = db.get_household(database, database.households.find_one()["slug"])["slug"]
    # first slug is already taken, second one is new
    slugs = iter([taken, "fresh-1234"])
    monkeypatch.setattr(db, "make_slug", lambda name: next(slugs))
    household = db.create_household(database, "second")
    assert household["slug"] == "fresh-1234"
    assert database.households.count_documents({}) == 2

# right now we have n as 7 but basically this gives up if it hits the upper limit of tries and still can't find a new thing.
def test_gives_up_after_n_tries(monkeypatch):
    database = fake_db()
    db.create_household(database, "first")
    taken = database.households.find_one()["slug"]
    # always returns a slug that's taken
    monkeypatch.setattr(db, "make_slug", lambda name: taken)
    with pytest.raises(Exception):
        db.create_household(database, "second")


def test_get_db_uses_env(monkeypatch):
    monkeypatch.setenv("MONGO_DBNAME", "testdb")
    monkeypatch.setattr(db, "MongoClient", mongomock.MongoClient)
    database = db.get_db()
    assert database.name == "testdb"