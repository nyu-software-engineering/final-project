import pytest

from validation import validate_assign_request


def good_body():
    return {
        "roommates": [{"name": "adil", "free_days": ["mon", "thu"]}],
        "chores": [
            {"name": "trash", "times_per_week": 2,
             "start_date": "2026-12-14", "end_date": "2027-05-15"}
        ],
    }


def test_good_body_passes():
    validate_assign_request(good_body())


def test_empty_lists_pass():
    validate_assign_request({"roommates": [], "chores": []})


@pytest.mark.parametrize("body", [None, [], "text", 3])
def test_body_must_be_object(body):
    with pytest.raises(ValueError, match="JSON object"):
        validate_assign_request(body)


@pytest.mark.parametrize("key", ["roommates", "chores"])
@pytest.mark.parametrize("value", [None, "adil", {}])
def test_top_level_lists_required(key, value):
    body = good_body()
    body[key] = value
    with pytest.raises(ValueError, match=key):
        validate_assign_request(body)


@pytest.mark.parametrize(
    "roommate, message",
    [
        ("adil", "must be an object"),
        ({"free_days": []}, "'name'"),
        ({"name": "  ", "free_days": []}, "'name'"),
        ({"name": "adil"}, "'free_days'"),
        ({"name": "adil", "free_days": "mon"}, "'free_days'"),
        ({"name": "adil", "free_days": ["monday"]}, "'free_days'"),
    ],
)
def test_bad_roommate(roommate, message):
    body = good_body()
    body["roommates"] = [roommate]
    with pytest.raises(ValueError, match=message):
        validate_assign_request(body)


def test_duplicate_roommate_names():
    body = good_body()
    body["roommates"] = [{"name": "adil", "free_days": []}] * 2
    with pytest.raises(ValueError, match="unique"):
        validate_assign_request(body)


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"name": ""}, "'name'"),
        ({"times_per_week": 0}, "times_per_week"),
        ({"times_per_week": 8}, "times_per_week"),
        ({"times_per_week": "2"}, "times_per_week"),
        ({"times_per_week": True}, "times_per_week"),
        ({"start_date": None}, "'start_date'"),
        ({"start_date": "12/14/2026"}, "YYYY-MM-DD"),
        ({"end_date": "2026-02-30"}, "YYYY-MM-DD"),
        ({"end_date": "2026-12-01"}, "before"),
    ],
)
def test_bad_chore(changes, message):
    body = good_body()
    body["chores"][0].update(changes)
    with pytest.raises(ValueError, match=message):
        validate_assign_request(body)


def test_chore_must_be_object():
    body = good_body()
    body["chores"] = ["trash"]
    with pytest.raises(ValueError, match="must be an object"):
        validate_assign_request(body)
