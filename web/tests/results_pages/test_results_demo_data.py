import mongomock

from results import demo_data


def test_update_elo_is_zero_sum():
    assert demo_data.update_elo(1200, 1200, 1.0) == (1216, 1184)
    a, b = demo_data.update_elo(1300, 1100, 0.5)
    assert round(a + b, 6) == 2400 and a < 1300


def test_demo_hand_chips_add_up():
    for hand_no, button in ((1, "x"), (2, "y")):
        hand = demo_data.demo_hand("m", hand_no, "x", "y")
        assert sum(a["amount"] for a in hand["actions"]) == hand["winners"][0]["amount"]
        assert hand["button"] == button


def test_seed_builds_a_round_robin():
    db = mongomock.MongoClient()["demo"]
    assert demo_data.seed(db, n_bots=4, saved_hands=3) == {
        "bots": 4,
        "matches": 6,
        "hands": 18,
    }
    assert db.hands.count_documents({}) == 18
    assert all(
        sum(r["net_chips"] for r in m["results"]) == 0 for m in db.matches.find()
    )
    ratings = list(db.ratings.find())
    assert abs(sum(r["elo"] for r in ratings) - 4800) < 1
    assert all(r["matches_played"] == 3 for r in ratings)

    demo_data.seed(db, n_bots=2, saved_hands=0)
    assert (db.bots.count_documents({}), db.hands.count_documents({})) == (2, 0)


def test_main_reads_the_environment(monkeypatch, capsys):
    client = mongomock.MongoClient()
    monkeypatch.setattr(demo_data, "MongoClient", lambda uri: client)
    monkeypatch.setenv("MONGO_DBNAME", "demo_db")
    demo_data.main()
    assert client["demo_db"].bots.count_documents({}) == 6
    assert "Seeded 6 bots" in capsys.readouterr().out
