from datetime import datetime

import mongomock
import pytest
from bson import ObjectId

from results import queries


def test_id_variants():
    oid = ObjectId()
    assert queries.id_variants(str(oid)) == [str(oid), oid]
    assert queries.id_variants(oid) == [oid, str(oid)]
    assert queries.id_variants("b1") == ["b1"]


@pytest.mark.parametrize(
    "value, expected",
    [
        (datetime(2026, 12, 1, 9, 5), "Dec 01, 2026 09:05"),
        ("2026-12-01T09:05:00", "Dec 01, 2026 09:05"),
        ("soon", "soon"),
        (None, "-"),
    ],
)
def test_format_when(value, expected):
    assert queries.format_when(value) == expected


def test_leaderboard(db, league):
    rows = queries.leaderboard(db)
    assert [(r["rank"], r["name"], r["elo"]) for r in rows] == [
        (1, "Ace", 1216),
        (2, "Chip", 1201),
        (3, "Bluff", 1190),
    ]
    assert [(r["wins"], r["losses"], r["draws"]) for r in rows] == [
        (1, 1, 0),
        (1, 0, 1),
        (0, 1, 1),
    ]
    assert (rows[0]["net_chips"], rows[0]["hands_won"], rows[0]["win_rate"]) == (
        300,
        105,
        0.5,
    )


def test_leaderboard_includes_unrated_and_unknown_bots(db, league):
    db.bots.insert_one({"name": "Newbie"})
    db.matches.insert_one(
        {
            "results": [
                {"bot_id": "ghost-000001", "net_chips": 100, "hands_won": 3},
                {"bot_id": "ghost-000002", "net_chips": -100, "hands_won": 2},
            ]
        }
    )
    rows = queries.leaderboard(db)
    assert [r["name"] for r in rows] == [
        "Ace",
        "Chip",
        "bot-000001",
        "Newbie",
        "bot-000002",
        "Bluff",
    ]
    assert (rows[3]["elo"], rows[3]["matches"], rows[3]["win_rate"]) == (1200, 0, 0.0)
    assert queries.leaderboard(mongomock.MongoClient()["empty"]) == []


def test_head_to_head(db, league):
    a, b, c = league["a"], league["b"], league["c"]
    cells = queries.head_to_head(db)["cells"]
    assert cells[(a, b)] == {
        "wins": 1,
        "losses": 0,
        "draws": 0,
        "net_chips": 500,
        "edge": "win",
    }
    assert cells[(b, a)]["edge"] == "loss"
    assert cells[(b, c)]["edge"] == "draw"
    assert (a, a) not in cells


def test_list_matches(db, league):
    data = queries.list_matches(db)
    assert [r["match_id"] for r in data["rows"]] == [
        league["m3"],
        league["m2"],
        league["m1"],
    ]
    assert [r["winner"] for r in data["rows"]] == [None, "Chip", "Ace"]
    assert [b["name"] for b in data["bots"]] == ["Ace", "Bluff", "Chip"]


@pytest.mark.parametrize(
    "filters, total",
    [
        ({}, 3),
        ({"bot": "a"}, 2),
        ({"bot": "a", "vs": "b"}, 1),
        ({"tournament": "tournament"}, 2),
    ],
)
def test_list_matches_filters(db, league, filters, total):
    resolved = {key: league[value] for key, value in filters.items()}
    assert queries.list_matches(db, **resolved)["total"] == total


def test_list_matches_pages(db, league):
    last = queries.list_matches(db, page=9, per_page=2)
    assert (last["page"], len(last["rows"])) == (2, 1)
    assert queries.list_matches(db, page=-3, per_page=2)["page"] == 1


def test_get_match(db, league):
    match = queries.get_match(db, league["m1"])
    assert [(p["name"], p["result"]) for p in match["players"]] == [
        ("Ace", "win"),
        ("Bluff", "loss"),
    ]
    assert match["tournament_id"] == league["tournament"]
    assert match["hands"][0] == {
        "hand_no": 1,
        "button": "Ace",
        "board": [],
        "winners": [{"name": "Bluff", "amount": 30, "hand": None}],
    }
    assert match["hands"][1]["button"] == "Bluff"
    assert len(match["hands"][1]["board"]) == 5


def test_missing_matches_and_hands(db, league):
    assert queries.get_match(db, "not-an-id") is None
    assert queries.get_match(db, str(ObjectId())) is None
    assert queries.get_hand(db, league["m1"], 2)["hand_no"] == 2
    assert queries.get_hand(db, league["m1"], 9) is None
    assert queries.get_hand(db, "not-an-id", 1) is None
