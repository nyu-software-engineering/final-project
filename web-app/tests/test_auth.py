from werkzeug.security import generate_password_hash

def test_signup(client):
    response = client.get("/signup")
    assert response.status_code == 200

def test_signup_empty_fields(client):
    response = client.post("/signup", data={"username": "", "email": "", "password": ""})
    assert response.status_code == 200

def test_signup_redirect(client, db):
    response = client.post(
        "/signup",
        data={"username": "Robert", "email": "rf222@example.com", "password": "password123"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert db.users.find_one({"username": "Robert"}) is not None

def test_login(client):
    response = client.get("/login")
    assert response.status_code == 200

def test_login_incorrect(client, db):
    db.users.insert_one({
        "username": "Robert",
        "email": "rf222@example.com",
        "password_hash": generate_password_hash("password123"),
    })

    response = client.post(
        "/login",
        data={"username": "Robert", "password": "incorrect"},
        follow_redirects=False,
    )

    assert response.status_code == 200

def test_logout(client, db):
    db.users.insert_one({
        "username": "Robert",
        "email": "rf222@example.com",
        "password_hash": generate_password_hash("password123"),
    })

    response = client.post(
        "/login",
        data={"username": "Robert", "password": "password123"},
        follow_redirects=False,
    )

    assert response.status_code == 302

    out = client.get("/logout", follow_redirects=False)

    assert out.status_code == 302
