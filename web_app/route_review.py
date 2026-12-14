"""Review walking itineraries around Washington Square Park."""


MIN_STOPS = 3
MAX_STOPS = 4
LONG_WALK_MINUTES = 10
RECOMMENDED_BUFFER = 5


def get_stop_ids(itinerary):
    """Return the place IDs in visiting order."""
    return [
        stop["place"]["id"]
        for stop in itinerary["stops"]
    ]


def get_stop_names(itinerary):
    """Return the names of all places on the route."""
    return [
        stop["place"]["name"]
        for stop in itinerary["stops"]
    ]


def calculate_walking_time(itinerary):
    """Calculate the total time spent walking."""
    return sum(
        stop["walk_minutes"]
        for stop in itinerary["stops"]
    )


def calculate_visit_time(itinerary):
    """Calculate the total time spent at the stops."""
    return sum(
        stop["place"]["visit_minutes"]
        for stop in itinerary["stops"]
    )


def calculate_route_cost(itinerary):
    """Calculate the estimated cost in cents."""
    return sum(
        stop["place"]["cost_cents"]
        for stop in itinerary["stops"]
    )


def calculate_total_time(itinerary):
    """Include both walking and visiting time."""
    walking = calculate_walking_time(itinerary)
    visiting = calculate_visit_time(itinerary)

    return walking + visiting


def get_longest_walk(itinerary):
    """Find the longest walking segment."""
    stops = itinerary["stops"]

    if not stops:
        return 0

    return max(stop["walk_minutes"] for stop in stops)


def get_walking_percentage(itinerary):
    """Calculate the percentage of the trip spent walking."""
    total = calculate_total_time(itinerary)

    if total == 0:
        return 0

    walking = calculate_walking_time(itinerary)

    return round(walking / total * 100, 1)


def check_stop_count(itinerary):
    """Check whether the route contains three or four stops."""
    count = len(itinerary["stops"])

    if count < MIN_STOPS:
        return ["The route has fewer than three stops."]

    if count > MAX_STOPS:
        return ["The route has more than four stops."]

    return []


def check_repeated_stops(itinerary):
    """Identify places visited more than once."""
    visited = set()
    repeated = set()
    issues = []

    for stop in itinerary["stops"]:
        place = stop["place"]
        place_id = place["id"]

        if place_id in visited and place_id not in repeated:
            issues.append(
                f"{place['name']} appears more than once."
            )
            repeated.add(place_id)

        visited.add(place_id)

    return issues


def check_time_limit(itinerary, time_limit):
    """Compare the actual itinerary total with the time limit."""
    total = calculate_total_time(itinerary)

    if total > time_limit:
        extra = total - time_limit

        return [
            f"The route exceeds the time limit by {extra} minutes."
        ]

    return []


def check_budget_limit(itinerary, budget_cents):
    """Check whether the route stays within budget."""
    total = calculate_route_cost(itinerary)

    if total > budget_cents:
        extra = (total - budget_cents) / 100

        return [
            f"The route exceeds the budget by ${extra:.2f}."
        ]

    return []


def check_required_stop(itinerary, locked_place_id):
    """Make sure the requested place remains on the route."""
    if locked_place_id is None:
        return []

    stop_ids = get_stop_ids(itinerary)

    if locked_place_id not in stop_ids:
        return [
            f"Required stop '{locked_place_id}' is missing."
        ]

    return []


def check_route_totals(itinerary):
    """Compare reported totals with individual stop estimates."""
    issues = []

    calculated_time = calculate_total_time(itinerary)
    calculated_cost = calculate_route_cost(itinerary)

    if calculated_time != itinerary["total_minutes"]:
        issues.append(
            "Reported route time does not match the stop estimates."
        )

    if calculated_cost != itinerary["total_cost_cents"]:
        issues.append(
            "Reported route cost does not match the stop estimates."
        )

    return issues


def check_long_walks(itinerary):
    """Flag walking segments that may need closer review."""
    warnings = []
    previous = "Washington Square Park"

    for stop in itinerary["stops"]:
        destination = stop["place"]["name"]
        minutes = stop["walk_minutes"]

        if minutes > LONG_WALK_MINUTES:
            warnings.append(
                f"The walk from {previous} to {destination} "
                f"takes approximately {minutes} minutes."
            )

        previous = destination

    return warnings


def check_time_buffer(itinerary, time_limit):
    """Check whether the walk leaves time for small delays."""
    remaining = time_limit - calculate_total_time(itinerary)

    if 0 <= remaining < RECOMMENDED_BUFFER:
        return [
            f"Only {remaining} minutes remain for possible delays."
        ]

    return []


def get_route_summary(itinerary, time_limit, budget_cents):
    """Summarize the itinerary for route review."""
    walking = calculate_walking_time(itinerary)
    visiting = calculate_visit_time(itinerary)
    total_time = walking + visiting
    total_cost = calculate_route_cost(itinerary)

    return {
        "stop_count": len(itinerary["stops"]),
        "stop_names": get_stop_names(itinerary),
        "walking_minutes": walking,
        "visit_minutes": visiting,
        "total_minutes": total_time,
        "total_cost_cents": total_cost,
        "remaining_minutes": time_limit - total_time,
        "remaining_budget_cents": budget_cents - total_cost,
        "longest_walk_minutes": get_longest_walk(itinerary),
        "walking_percentage": get_walking_percentage(itinerary),
    }


def review_route(
    itinerary,
    time_limit,
    budget_cents,
    locked_place_id=None,
):
    """Review a generated itinerary and return the results."""
    if time_limit < 0 or budget_cents < 0:
        raise ValueError(
            "Time and budget limits must be nonnegative."
        )

    issues = []
    warnings = []

    issues.extend(check_stop_count(itinerary))
    issues.extend(check_repeated_stops(itinerary))
    issues.extend(check_time_limit(itinerary, time_limit))
    issues.extend(check_budget_limit(itinerary, budget_cents))
    issues.extend(check_required_stop(itinerary, locked_place_id))
    issues.extend(check_route_totals(itinerary))

    warnings.extend(check_long_walks(itinerary))
    warnings.extend(check_time_buffer(itinerary, time_limit))

    summary = get_route_summary(
        itinerary,
        time_limit,
        budget_cents,
    )

    return {
        "valid": not issues,
        "issues": issues,
        "warnings": warnings,
        "summary": summary,
    }
