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
