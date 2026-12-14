from datetime import date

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