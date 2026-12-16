from bson import ObjectId

from app import seed_presets


def test_bots_page_lists_only_presets(client, db):
    seed_presets(db)
    db.bots.insert_one({"name": "Mine", "owner": "veer", "sliders": {}})
    page = client.get("/bots")
    assert page.status_code == 200
    assert b"Rock" in page.data
    assert b"Mine" not in page.data


def test_bot_page(client, db):
    seed_presets(db)
    rock = db.bots.find_one({"name": "Rock"})
    page = client.get(f"/bots/{rock['_id']}")
    assert page.status_code == 200
    assert b"Rock" in page.data


def test_bot_page_missing(client):
    assert client.get("/bots/not-an-id").status_code == 404
    assert client.get(f"/bots/{ObjectId()}").status_code == 404


def test_seed_presets_leaves_user_bots_alone(db):
    db.bots.insert_one({"name": "Rock", "owner": "veer", "sliders": {"tightness": 0.1}})
    seed_presets(db)
    seed_presets(db)
    assert db.bots.count_documents({"name": "Rock"}) == 2
    assert db.bots.find_one({"name": "Rock", "owner": "veer"})["sliders"] == {"tightness": 0.1}
