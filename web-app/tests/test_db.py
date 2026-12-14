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

def test_list_roommates_only_shows_that_household():
    database = fake_db()
    ours = db.create_household(database, "ours")
    theirs = db.create_household(database, "theirs")
    db.add_roommate(database, ours["_id"], "Adil", ["mon"])
    db.add_roommate(database, ours["_id"], "Pope", ["tue"])
    db.add_roommate(database, theirs["_id"], "Khidir", ["wed"])
    names = [r["name"] for r in db.list_roommates(database, ours["_id"])]
    assert names == ["Adil", "Pope"]

def test_add_chore_saves_it():
    database = fake_db()
    household = db.create_household(database, "ours")

    chore = db.add_chore(
        database,
        household["_id"],
        "Take out trash",
        2,
        "2026-12-14",
        "2027-05-15",
    )

    assert chore["household_id"] == household["_id"]
    assert chore["name"] == "Take out trash"
    assert chore["times_per_week"] == 2
    assert chore["start_date"] == "2026-12-14"
    assert chore["end_date"] == "2027-05-15"
    assert database.chores.count_documents({}) == 1

def test_list_chores_only_shows_that_household():
    database = fake_db()
    ours = db.create_household(database, "ours")
    theirs = db.create_household(database, "theirs")
    db.add_chore(database, ours["_id"], "Trash", 2, "2026-12-14", "2027-05-15")
    db.add_chore(database, ours["_id"], "Dishes", 3, "2026-12-14", "2027-05-15")
    db.add_chore(database, theirs["_id"], "Floors", 1, "2026-12-14", "2027-05-15")

    names = [chore["name"] for chore in db.list_chores(database, ours["_id"])]

    assert names == ["Trash", "Dishes"]