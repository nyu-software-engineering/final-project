"""Try the game API by hand. A scratch file: don't commit it."""

import requests

BASE = "http://localhost:5001"


def show(label, response):
    """Print the status code and the interesting parts of the reply."""
    data = response.json()
    if "plots" in data:
        data = {key: data[key] for key in ("day", "energy", "coins", "score", "status")}
    print(f"{label}: {response.status_code} {data}")


show("health", requests.get(f"{BASE}/health"))

game = requests.post(f"{BASE}/games")
game_id = game.json()["id"]
show("new game", game)

url = f"{BASE}/games/{game_id}"
show("plant", requests.post(f"{url}/action", json={"type": "plant", "row": 0, "col": 0}))
show("harvest too early (expect 400)", requests.post(f"{url}/action", json={"type": "harvest", "row": 0, "col": 0}))
show("bad type (expect 400)", requests.post(f"{url}/action", json={"type": "dance", "row": 0, "col": 0}))
show("off the grid (expect 400)", requests.post(f"{url}/action", json={"type": "plant", "row": 9, "col": 0}))
show("unknown game (expect 404)", requests.get(f"{BASE}/games/{'0' * 24}"))

for _ in range(30):  # play through the whole season
    response = requests.post(f"{url}/end-day")
show("day 30 ends the season", response)
show("end day after the season (expect 400)", requests.post(f"{url}/end-day"))
show("initials", requests.post(f"{url}/initials", json={"initials": "abc"}))
show("leaderboard", requests.get(f"{BASE}/leaderboard"))