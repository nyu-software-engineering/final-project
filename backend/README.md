# Game sessions

Run the commands below from the repository root. The backend uses Python
3.10 or newer, Flask for HTTP routes and PyMongo for storage.

## Set up and test

Create a virtual environment or activate your existing one. On macOS or Linux
with Python 3.10 installed, run

```sh
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

Run the backend tests with

```sh
python -m unittest discover -s tests -v
```

The tests use Flask's test client, a simulated identity and a mock collection.
They require no running server, database or credentials. The suite covers
the session model, repository commands and HTTP routes. Testing concurrent
writes against MongoDB requires a separate live database check.

To measure line coverage with the Python standard library, run

```sh
python -m trace --count --summary --coverdir "$(mktemp -d)" --module unittest discover -s tests
```

Read the rows for `backend.game_sessions`, `backend.session_repository` and
`backend.session_routes`. The course minimum is 80% per custom subsystem.

## Register the routes

In the host Flask application's setup code, call this helper once per app
before serving requests. Pass an existing PyMongo collection configured for
acknowledged writes and the authentication team's identity callback.

```python
from backend.session_repository import SessionRepository
from backend.session_routes import create_session_blueprint


def register_sessions(app, collection, current_user_id):
    repository = SessionRepository(collection)
    app.register_blueprint(create_session_blueprint(repository, current_user_id))
    return repository
```

Pass the function itself as `current_user_id`. Flask calls it on each request.
It must return the authenticated player's nonempty string ID or `None` when
signed out. Use the verified identity from the authentication layer. Never
take the ID directly from request fields or a client-supplied identity header.

| Request | Expected response |
| --- | --- |
| `POST /api/sessions` with an empty body or `{}` | 201 with the new state and a `Location` header for subsequent reads |
| `GET /api/sessions/<session_id>` | 200 with the owner's current or completed game state |
| `GET /api/sessions/history` | 200 with your completed games, newest first, or `[]`. Each entry includes `session_id`, `total_score` and an ISO 8601 UTC `completed_at` timestamp. |
| `GET /api/sessions/stats` | 200 with `total_games_played`, `highest_score`, `average_score` and `total_points_earned` for your completed games. All four are zero if you have no completed games. |
| `GET /api/sessions/leaderboard` | 200 with rankings or an empty JSON array |

All routes reject query parameters. Invalid inputs or malformed session
UUIDs return 400. Missing authentication returns 401. Missing games and games
owned by another player both return 404.

The leaderboard returns each player's highest completed score in descending
order. Entries look like `{"rank": 1, "user_id": "alice", "score": 10}`.
Ties share a rank (1, 1, 3) and sort by user ID. Authenticated players can
see these IDs, so use identifiers suitable for display.

Individual game responses include `session_id`, `status`, `total_score`, `completed_turns`,
`turns`, `started_at` and `completed_at`. Each turn includes `turn_id`,
`question_id` and `points`. Timestamps use ISO 8601 UTC. The completion time
is null while the session is active.

## Connect the game engine

Use the repository returned by `register_sessions` inside the backend. For
player-initiated actions, first verify ownership with
`repository.get_session(session_id, owner_id=player_id)`. Stop if it returns
`None`. Only the engine determines awards and when the game ends.

```python
from backend.game_sessions import Turn

# After the engine validates a turn and calculates the award
repository.record_points(session_id, Turn(turn_id, question_id, points))

# Only when the engine signals the end of the game
if game_over:
    repository.complete_session(session_id)
```

Reuse the same string turn ID when retrying an award. Each successful write
appends the turn and increments both counters atomically. Completion is a
separate write. If a write raises `SessionConflict`, reload the owner's
state before deciding how to proceed. The game may be missing, completed,
or already contain that turn. Neither write has a public HTTP endpoint.
