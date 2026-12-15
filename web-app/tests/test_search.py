from conftest import make_image


def test_search_by_title(logged_in, db, fs, user_id):
    make_image(db, fs, user_id, title="Museum Eagle")
    make_image(db, fs, user_id, title="Mountain")

    response = logged_in.get("/home?search=Museum")

    assert response.status_code == 200
    assert b"Museum Eagle" in response.data
    assert b"Mountain" not in response.data


def test_search_case_insensitive(logged_in, db, fs, user_id):
    make_image(db, fs, user_id, title="Museum Eagle")

    response = logged_in.get("/home?search=EAGLE")

    assert response.status_code == 200
    assert b"Museum Eagle" in response.data


def test_search_misc(logged_in, db, fs, user_id):
    image = make_image(db, fs, user_id, title="Landscape")

    db.images.update_one(
        {"_id": image["_id"]},
        {"$set": {"misc": "Summer vacation"}}
    )

    response = logged_in.get("/home?search=vacation")

    assert response.status_code == 200
    assert b"Landscape" in response.data


def test_search_no_results(logged_in, image):
    response = logged_in.get("/home?search=nonexistent")

    assert response.status_code == 200
    assert b"No images found" in response.data


def test_search_empty(logged_in, db, fs, user_id):
    make_image(db, fs, user_id, title="Museum Eagle")
    make_image(db, fs, user_id, title="Mountain")

    response = logged_in.get("/home?search=")

    assert response.status_code == 200
    assert b"Museum Eagle" in response.data
    assert b"Mountain" in response.data


def test_search_private_images(
    logged_in, db, fs, user_id, other_user_id
):
    make_image(db, fs, user_id, title="Cat Photo")
    make_image(db, fs, other_user_id, title="Cat Private")

    response = logged_in.get("/home?search=Cat")

    assert response.status_code == 200
    assert b"Cat Photo" in response.data
    assert b"Cat Private" not in response.data


def test_search_special_characters(logged_in, db, fs, user_id):
    make_image(db, fs, user_id, title="Photo.jpg")
    make_image(db, fs, user_id, title="PhotoXjpg")

    response = logged_in.get("/home?search=.")

    assert response.status_code == 200
    assert b"Photo.jpg" in response.data
    assert b"PhotoXjpg" not in response.data


def test_home_confidence_display(logged_in, db, image):
    db.images.update_one(
        {"_id": image["_id"]},
        {"$set": {"classification": "hum", "confidence": 0.957}}
    )

    response = logged_in.get("/home")

    assert response.status_code == 200
    assert b"95.70%" in response.data