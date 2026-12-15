from urllib.parse import urlencode
from datetime import date, timedelta

def build_rrule(day, end_date):
    day_code = day[:2].upper()
    until = date.fromisoformat(end_date).strftime("%Y%m%d")
    return f"RRULE:FREQ=WEEKLY;BYDAY={day_code};UNTIL={until}"

def first_date(day, start_date):
    weekdays = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    target = weekdays.index(day.lower()[:3])

    start = date.fromisoformat(start_date)
    offset = (target - start.weekday()) % 7

    return (start + timedelta(days=offset)).isoformat()

def build_gcal_link(chore, day, start, end, edit_url):
    first = date.fromisoformat(first_date(day, start))
    next_day = first + timedelta(days=1)

    params = {
        "action": "TEMPLATE",
        "text": chore,
        "dates": f"{first:%Y%m%d}/{next_day:%Y%m%d}",
        "recur": build_rrule(day, end),
        "details": f"Created with ChoreCal\nEdit at: {edit_url}",
    }

    return "https://calendar.google.com/calendar/render?" + urlencode(params)