from scheduler import assign

DATES = {"start_date": "2026-12-14", "end_date": "2027-05-15"}
EVERY_DAY = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def chore(name, times):
    return {"name": name, "times_per_week": times, **DATES}


def people(*names, free_days=EVERY_DAY):
    return [{"name": n, "free_days": list(free_days)} for n in names]


def who_did(result):
    return [(a["chore"], a["day"], a["person"]) for a in result["assignments"]]


def test_single_roommate_gets_every_slot():
    result = assign(people("alissa"), [chore("trash", 2)])
    assert who_did(result) == [("trash", "mon", "alissa"), ("trash", "thu", "alissa")]
    assert result["unassigned"] == []


def test_tie_goes_to_name_first_alphabetically():
    result = assign(people("pope", "adil"), [chore("trash", 1)])
    assert who_did(result) == [("trash", "mon", "adil")]


def test_fewest_chores_goes_next():
    result = assign(people("adil", "pope"), [chore("trash", 2), chore("dishes", 2)])
    assert who_did(result) == [
        ("trash", "mon", "adil"),
        ("trash", "thu", "pope"),
        ("dishes", "mon", "adil"),
        ("dishes", "thu", "pope"),
    ]


def test_load_stays_even():
    roommates = people("adil", "alissa", "khidir", "pope")
    chores = [chore("trash", 3), chore("dishes", 7), chore("floors", 2)]
    result = assign(roommates, chores)
    counts = [sum(a["person"] == r["name"] for a in result["assignments"]) for r in roommates]
    assert sum(counts) == 12
    assert max(counts) - min(counts) <= 1


def test_only_free_roommates_are_picked():
    roommates = [
        {"name": "adil", "free_days": ["mon"]},
        {"name": "pope", "free_days": ["thu"]},
    ]
    result = assign(roommates, [chore("trash", 2)])
    assert who_did(result) == [("trash", "mon", "adil"), ("trash", "thu", "pope")]


def test_free_roommate_wins_even_with_more_chores():
    roommates = [
        {"name": "adil", "free_days": EVERY_DAY},
        {"name": "pope", "free_days": ["tue"]},
    ]
    result = assign(roommates, [chore("trash", 2)])
    assert who_did(result) == [("trash", "mon", "adil"), ("trash", "thu", "adil")]


def test_slot_nobody_is_free_for_is_unassigned():
    roommates = people("adil", free_days=["mon"])
    result = assign(roommates, [chore("trash", 2)])
    assert who_did(result) == [("trash", "mon", "adil")]
    assert result["unassigned"] == [{"chore": "trash", "day": "thu", **DATES}]


def test_no_roommates_leaves_everything_unassigned():
    result = assign([], [chore("trash", 2)])
    assert result["assignments"] == []
    assert [s["day"] for s in result["unassigned"]] == ["mon", "thu"]


def test_no_chores_gives_empty_schedule():
    assert assign(people("adil"), []) == {"assignments": [], "unassigned": []}


def test_dates_pass_through_per_chore():
    chores = [
        {"name": "trash", "times_per_week": 1, "start_date": "2026-12-14", "end_date": "2027-01-31"},
        {"name": "dishes", "times_per_week": 1, "start_date": "2027-02-01", "end_date": "2027-05-15"},
    ]
    result = assign(people("adil"), chores)
    dates = [(a["chore"], a["start_date"], a["end_date"]) for a in result["assignments"]]
    assert dates == [("trash", "2026-12-14", "2027-01-31"), ("dishes", "2027-02-01", "2027-05-15")]
