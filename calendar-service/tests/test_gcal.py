from urllib.parse import urlparse, parse_qs
from gcal import build_rrule, first_date, build_gcal_link

def test_build_rrule_monday():
    assert build_rrule("Monday", "2027-01-31") == (
        "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270131"
    )

def test_build_rrule_friday():
    assert build_rrule("Friday", "2027-02-05") == (
        "RRULE:FREQ=WEEKLY;BYDAY=FR;UNTIL=20270205"
    )

def test_first_date_same_day():
    assert first_date("mon", "2026-12-14") == "2026-12-14"


def test_first_date_later_in_week():
    assert first_date("fri", "2026-12-14") == "2026-12-18"


def test_first_date_next_week():
    assert first_date("mon", "2026-12-18") == "2026-12-21"


def test_first_date_full_weekday():
    assert first_date("Monday", "2026-12-14") == "2026-12-14"


def test_first_date_next_year():
    assert first_date("fri", "2026-12-31") == "2027-01-01"

def test_build_rrule_abbreviated_day():
    assert build_rrule("mon", "2027-01-31") == (
        "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270131"
    )


def test_build_gcal_link_details():
    edit_url = "https://example.com/h/abc123"
    link = build_gcal_link(
        "Laundry", "mon", "2026-12-14",
        "2027-01-31", edit_url
    )
    params = parse_qs(urlparse(link).query)

    assert params["details"] == [
        f"Created with ChoreCal\nEdit at: {edit_url}"
    ]

def test_build_gcal_link():
    link = build_gcal_link(
        "Laundry", "mon", "2026-12-14", "2027-01-31",
        "https://example.com/h/abc123"
    )
    params = parse_qs(urlparse(link).query)

    assert params["action"] == ["TEMPLATE"]
    assert params["text"] == ["Laundry"]
    assert params["dates"] == ["20261214/20261215"]
    assert params["recur"] == [
        "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270131"
    ]


def test_build_gcal_link_encoded_name():
    link = build_gcal_link(
        "Clean kitchen & bathroom",
        "fri",
        "2026-12-14",
        "2027-01-31",
        "https://example.com/h/abc123"
    )
    params = parse_qs(urlparse(link).query)

    assert params["text"] == ["Clean kitchen & bathroom"]
    assert params["dates"] == ["20261218/20261219"]