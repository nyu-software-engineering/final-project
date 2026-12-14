from gcal import build_rrule, first_date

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