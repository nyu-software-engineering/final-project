import mongomock
from app import create_app

def test_home_page_loads():
    app = create_app()
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Split chores" in response.data

def make_client():
    database = mongomock.MongoClient().chorecal
    app = create_app(database)
    return app.test_client(), database

def test_create_household_redirects_to_its_page():
    client, database = make_client()

    response = client.post("/households", data={"name": "Apartment 4B"})

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/h/apartment-4b-")
    assert database.households.count_documents({}) == 1


def test_create_household_with_no_name_goes_home():
    client, database = make_client()

    response = client.post("/households", data={"name": "   "})

    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    assert database.households.count_documents({}) == 0
