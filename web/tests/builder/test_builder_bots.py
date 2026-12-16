import pytest
from bson import ObjectId

from builder.bots import (
    SLIDER_KEYS,
    BotError,
    bot_rows,
    create_bot,
    get_bot,
    parse_bot,
)


def form(**changes):
    data = {"name": "Rocky", "owner": "tester", **dict.fromkeys(SLIDER_KEYS, "0.7")}
    data.update(changes)
    return data


def test_parse_bot_reads_name_owner_and_sliders():
    bot = parse_bot(form(name="  Rocky  "))
    assert bot["name"] == "Rocky"
    assert bot["owner"] == "tester"
    assert bot["sliders"] == dict.fromkeys(SLIDER_KEYS, 0.7)


def test_missing_slider_defaults_to_half():
    data = form()
    del data["bluff"]
    assert parse_bot(data)["sliders"]["bluff"] == 0.5


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"name": ""}, "name must be 1-30 characters"),
        ({"name": "   "}, "name must be 1-30 characters"),
        ({"name": "x" * 31}, "name must be 1-30 characters"),
        ({"owner": ""}, "owner is required"),
        ({"bluff": "lots"}, "bluff must be a number"),
        ({"tilt": "1.5"}, "tilt must be between 0 and 1"),
        ({"adapt": "-0.1"}, "adapt must be between 0 and 1"),
        ({"position": "nan"}, "position must be between 0 and 1"),
    ],
)
def test_parse_bot_rejects_bad_input(changes, message):
    with pytest.raises(BotError, match=message):
        parse_bot(form(**changes))


def test_create_bot_saves_with_created_at(db):
    bot_id = create_bot(db, parse_bot(form()))
    doc = db.bots.find_one({"_id": ObjectId(bot_id)})
    assert doc["name"] == "Rocky"
    assert "created_at" in doc


def test_names_are_unique_per_owner(db):
    create_bot(db, parse_bot(form()))
    with pytest.raises(BotError, match="already have a bot"):
        create_bot(db, parse_bot(form()))
    create_bot(db, parse_bot(form(owner="someone else")))
    assert db.bots.count_documents({"name": "Rocky"}) == 2


def test_get_bot_handles_bad_and_unknown_ids(db):
    assert get_bot(db, "not-an-id") is None
    assert get_bot(db, str(ObjectId())) is None


def test_bot_rows_use_ratings_or_start_at_1200(db):
    rated = create_bot(db, parse_bot(form(name="Rated")))
    create_bot(db, parse_bot(form(name="New")))
    db.ratings.insert_one({"_id": rated, "elo": 1234.6, "matches_played": 3})
    rows = {row["name"]: row for row in bot_rows(db)}
    assert rows["Rated"]["elo"] == 1235
    assert rows["Rated"]["matches"] == 3
    assert rows["New"]["elo"] == 1200
    assert rows["New"]["matches"] == 0


def test_build_page_has_all_sliders(client):
    text = client.get("/bots/new").get_data(as_text=True)
    assert text.count('type="range"') == 8
    assert "plays only premium hands" in text


def test_posting_a_bot_redirects_to_its_page(client, db):
    response = client.post("/bots/new", data=form())
    bot = db.bots.find_one()
    assert response.status_code == 302
    assert response.headers["Location"].endswith(f"/bots/{bot['_id']}")
    text = client.get(f"/bots/{bot['_id']}").get_data(as_text=True)
    assert "Rocky" in text
    assert "0.70" in text


def test_bad_bot_shows_error_and_keeps_input(client, db):
    response = client.post("/bots/new", data=form(name="Keep me", tilt="2"))
    text = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "tilt must be between 0 and 1" in text
    assert 'value="Keep me"' in text
    assert db.bots.count_documents({}) == 0


def test_bots_page_lists_bots(client, db):
    create_bot(db, parse_bot(form(name="Listed")))
    assert "Listed" in client.get("/bots").get_data(as_text=True)


def test_empty_bots_page(client):
    assert "No bots yet" in client.get("/bots").get_data(as_text=True)


def test_unknown_bot_page_is_404(client):
    assert client.get("/bots/not-an-id").status_code == 404
