import mongomock
import pytest

from app import create_app


@pytest.fixture
def db():
    return mongomock.MongoClient()["poker_arena"]


@pytest.fixture
def client(db):
    return create_app(db).test_client()


def register(client, username="veer", password="pw"):
    return client.post("/register", data={"username": username, "password": password})


def logged_in_user(client):
    with client.session_transaction() as session:
        return session.get("user")


def test_home_and_health(client):
    assert client.get("/").status_code == 200
    assert client.get("/health").get_json() == {"status": "ok"}


def test_create_app_connects_to_mongo(monkeypatch):
    monkeypatch.setattr("app.MongoClient", mongomock.MongoClient)
    monkeypatch.setenv("MONGO_DBNAME", "test_arena")
    app = create_app()
    assert app.config["DB"].name == "test_arena"
    assert app.config["DB"].bots.count_documents({}) == 6


def test_bot_names_unique_per_owner(db):
    create_app(db)
    db.bots.insert_one({"name": "Ace", "owner": "a"})
    db.bots.insert_one({"name": "Ace", "owner": "b"})
    with pytest.raises(mongomock.DuplicateKeyError):
        db.bots.insert_one({"name": "Ace", "owner": "a"})


def test_register_logs_in(client, db):
    assert client.get("/register").status_code == 200
    response = register(client, username=" veer ")
    assert response.status_code == 302
    assert db.users.find_one({"username": "veer"})["password_hash"] != "pw"
    assert logged_in_user(client) == "veer"


def test_register_rejects_missing_and_taken(client):
    assert b"Username and password are required." in register(client, username="").data
    register(client)
    assert b"That username is taken." in register(client, password="other").data


def test_login_and_logout(client):
    register(client)
    client.get("/logout")
    assert logged_in_user(client) is None
    assert client.get("/login").status_code == 200
    response = client.post("/login", data={"username": "veer", "password": "pw"})
    assert response.status_code == 302
    assert logged_in_user(client) == "veer"


def test_login_rejects_bad_credentials(client):
    register(client)
    client.get("/logout")
    for username, password in [("veer", "nope"), ("ghost", "pw")]:
        page = client.post("/login", data={"username": username, "password": password})
        assert b"Wrong username or password." in page.data
        assert logged_in_user(client) is None
