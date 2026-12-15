"""Registration through the HTML form and real user persistence logic."""

import re
from unittest.mock import MagicMock

import pytest
from pymongo.errors import ConnectionFailure, DuplicateKeyError
from werkzeug.security import check_password_hash

from app import create_app


@pytest.fixture
def db(monkeypatch):
    database = MagicMock()
    monkeypatch.setattr("auth.get_db", lambda: database)
    return database


@pytest.fixture
def client(db):
    return create_app({"APP_ENV": "testing", "SECRET_KEY": "test"}).test_client()


@pytest.fixture
def form(client):
    page = client.get("/register")
    assert page.status_code == 200
    token = re.search(r'name="csrf_token" value="([^"]+)"', page.text)
    return {
        "csrf_token": token.group(1),
        "username": "  Player_1 ",
        "email": " Player@Example.com ",
        "password": " secret banana ",
    }


def test_registration_stores_hash_and_redirects_once(client, form, db):
    response = client.post("/register", data=form)
    assert response.status_code == 303
    assert response.location == "/register"
    page = client.get(response.location)
    assert "Account created!" in page.text
    assert "Account created!" not in client.get("/register").text
    assert client.post("/register", data=form).status_code == 400
    db.users.insert_one.assert_called_once()
    user = db.users.insert_one.call_args.args[0]
    assert user["username"] == "Player_1"
    assert user["username_normalized"] == "player_1"
    assert user["email_normalized"] == "player@example.com"
    assert check_password_hash(user["password_hash"], form["password"])
    assert form["password"] not in str(user)
    assert user["password_hash"] not in page.text


@pytest.mark.parametrize(
    "field,value",
    [
        ("username", "  "),
        ("username", "x" * 31),
        ("username", "bad@name"),
        ("email", "broken@"),
        ("email", "two words@example.com"),
        ("password", "short"),
        ("password", " " * 10),
        ("password", "x" * 129),
    ],
)
def test_invalid_form(client, form, db, field, value):
    form[field] = value
    response = client.post("/register", data=form)
    assert response.status_code == 400
    assert 'role="alert"' in response.text
    db.users.insert_one.assert_not_called()


def test_rerender_escapes_input_and_omits_password(client, form, db):
    form["username"] = "<script>alert(1)</script>"
    response = client.post("/register", data=form)
    assert "&lt;script&gt;" in response.text
    assert form["password"] not in response.text
    db.users.insert_one.assert_not_called()


def test_token_required_and_bound_to_session(client, form, db):
    other = client.application.test_client()
    assert other.post("/register", data=form).status_code == 400
    del form["csrf_token"]
    assert client.post("/register", data=form).status_code == 400
    db.users.insert_one.assert_not_called()


@pytest.mark.parametrize(
    "error,status",
    [(DuplicateKeyError("private"), 409), (ConnectionFailure("private"), 503)],
)
def test_database_errors_keep_form_safe(client, form, db, error, status):
    db.users.insert_one.side_effect = error
    response = client.post("/register", data=form)
    assert response.status_code == status
    assert 'role="alert"' in response.text
    assert "private" not in response.text
    assert form["password"] not in response.text
    assert form["csrf_token"] in response.text
