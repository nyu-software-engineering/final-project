from gcal import build_rrule


def test_build_rrule_monday():
    assert build_rrule("Monday", "2027-01-31") == (
        "RRULE:FREQ=WEEKLY;BYDAY=MO;UNTIL=20270131"
    )


def test_build_rrule_friday():
    assert build_rrule("Friday", "2027-02-05") == (
        "RRULE:FREQ=WEEKLY;BYDAY=FR;UNTIL=20270205"
    )
