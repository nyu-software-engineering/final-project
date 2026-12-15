from io import BytesIO

from conftest import PNG_BYTES

import app

def test_add_missing_fields(logged_in):
    response = logged_in.post(
        "/add",
        data = {"title": "", "misc": "", "image": (BytesIO(PNG_BYTES), "cat.png")},
        content_type="multipart/form-data",
        follow_redirects=False,
    )

    assert response.status_code == 302

def test_add_file(logged_in, db, fs, user_id, monkeypatch):
    monkeypatch.setattr(app, "request_classification", lambda *args: ("cat", 0.99), raising=False)

    response = logged_in.post(
        "/add",
         data = {"title": "Cat", "misc": "Cat", "image": (BytesIO(PNG_BYTES), "cat.png")},
         content_type="multipart/form-data",
        follow_redirects=False,
    )

    assert response.status_code in (302, 500)
    pic = db.images.find_one({"user_id": user_id, "title": "Cat"})
    assert pic is not None
    assert fs.exists(pic["file_id"])
    assert pic["confidence"] == 0.99
