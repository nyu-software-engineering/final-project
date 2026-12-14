from datetime import date, timedelta

DAYS = {
    "Monday": "MO",
    "Tuesday": "TU",
    "Wednesday": "WE",
    "Thursday": "TH",
    "Friday": "FR",
    "Saturday": "SA",
    "Sunday": "SU",
}


def build_rrule(day, end_date):
    day_code = DAYS[day]
    until = date.fromisoformat(end_date).strftime("%Y%m%d")
    return f"RRULE:FREQ=WEEKLY;BYDAY={day_code};UNTIL={until}"

def first_date(day, start_date):
    weekdays = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    target = weekdays.index(day.lower()[:3])

    start = date.fromisoformat(start_date)
    offset = (target - start.weekday()) % 7

    return (start + timedelta(days=offset)).isoformat()