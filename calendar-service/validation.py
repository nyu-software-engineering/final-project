from datetime import date

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def validate_links_request(data):
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")

    assignments = data.get("assignments")
    edit_url = data.get("edit_url")

    if not isinstance(assignments, list):
        raise ValueError("Assignments must be a list")

    if not isinstance(edit_url, str) or not edit_url.strip():
        raise ValueError("Edit URL must be a non-empty string")

    required_fields = [
        "person",
        "chore",
        "day",
        "start_date",
        "end_date",
    ]

    for assignment in assignments:
        if not isinstance(assignment, dict):
            raise ValueError("Assignment must be an object")

        for field in required_fields:
            value = assignment.get(field)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Missing or invalid field: {field}")

        if assignment["day"] not in DAYS:
            raise ValueError("Invalid weekday")

        try:
            date.fromisoformat(assignment["start_date"])
            date.fromisoformat(assignment["end_date"])
        except ValueError:
            raise ValueError("Invalid date format") from None
