def test_delete_wrong(logged_in):
    response = logged_in.post("/delete/wrong", follow_redirects=False)
    assert response.status_code == 302

def test_delete_other(logged_in, db, fs, other_image):
    response = logged_in.post(f"/delete/{other_image['_id']}", follow_redirects=False)
    assert response.status_code == 302
    assert db.images.find_one({"_id": other_image["_id"]}) is not None
    assert fs.exists(other_image["file_id"])

def test_delete(logged_in, db, fs, image):
    response = logged_in.post(f"/delete/{image['_id']}", follow_redirects=False)
    assert response.status_code == 302
    assert db.images.find_one({"_id": image["_id"]}) is None
    assert not fs.exists(image["file_id"])
