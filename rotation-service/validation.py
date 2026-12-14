"""Input checks for POST /assign."""


def validate_assign_request(data):
    """Raise ValueError with a readable message if the body is not usable."""
    if not isinstance(data, dict):
        raise ValueError("body must be a JSON object")
    roommates = data.get("roommates")
    chores = data.get("chores")
    if not isinstance(roommates, list):
        raise ValueError("'roommates' must be a list")
    if not isinstance(chores, list):
        raise ValueError("'chores' must be a list")
