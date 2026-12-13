import mongomock
from app import create_app

def make_client():
    database = mongomock.MongoClient().chorecal
    app = create_app(database)
    return app.test_client(), database

def test_home_page_loads():
    app = create_app()
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Split chores" in response.data

def test_create_household_redirects_to_its_page():
    client, database = make_client()

    response = client.post("/households", data={"name": "Apartment 4B"})

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/h/apartment-4b-")
    assert database.households.count_documents({}) == 1

def test_household_page_shows_name_and_code():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.get("/h/" + slug)

    assert response.status_code == 200
    assert b"Apartment 4B" in response.data
    assert slug.encode() in response.data

def test_household_page_not_found():
    client, database = make_client()
    response = client.get("/h/nope-1234")
    assert response.status_code == 404

def test_create_household_with_no_name_goes_home():
    client, database = make_client()

    response = client.post("/households", data={"name": "   "})

    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    assert database.households.count_documents({}) == 0

def test_join_with_real_code_redirects():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.get("/join?code=" + slug)

    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug

def test_join_ignores_caps_and_spaces():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.get("/join", query_string={"code": "  " + slug.upper() + " "})

    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug

def test_join_with_wrong_code_shows_not_found():
    client, database = make_client()

    response = client.get("/join?code=nope-1234")

    assert response.status_code == 404
    assert b"No household found" in response.data

def test_add_roommate_saves_and_redirects():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]
    response = client.post("/h/" + slug + "/roommates", data={"name": "Adil", "free_days": ["mon", "thu"]})
    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug
    roommate = database.roommates.find_one()
    assert roommate["name"] == "Adil"
    assert roommate["free_days"] == ["mon", "thu"]

def test_add_roommate_with_no_days_saves_nothing():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]
    response = client.post("/h/" + slug + "/roommates", data={"name": "Adil"})
    assert response.status_code == 400
    assert b"Pick at least one day" in response.data
    assert database.roommates.count_documents({}) == 0