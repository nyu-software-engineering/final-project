# MongoDB Data Contract

## 1. Overview

Monkey Mayhem uses MongoDB to store player accounts, game preferences
and gameplay history.

The database consists of two collections:

- `users` stores account information and player preferences.
- `runs` stores individual game sessions and their results.

Player progress and leaderboard statistics are calculated from completed
game sessions.

## 2. Data Ownership

| Responsibility | Owner |
|---|---|
| Database connection and indexes | Biniam |
| Account and settings persistence | Biniam |
| Game history, progress and leaderboard aggregation | Biniam |
| Authentication and password hashing | Abel |
| Score calculation and result validation | Abel |
| API endpoints and HTTP responses | Abel |

The web application accesses MongoDB through the data layer located
in `web-app/data/`.

## 3. Naming and Storage Conventions

- All field names and function names use snake_case.
- MongoDB ObjectId is used for user and run identifiers.
- All timestamps are stored in UTC.
- Account identifiers are normalized consistently before lookup.
- Passwords are stored as hashes only.
- Database credentials are supplied through environment variables.

## 4. Users Collection

The `users` collection stores one document per registered player.

| Field | Type | Required | Description |
|---|---|---|---|
| _id | ObjectId | Yes | Unique player identifier |
| username | String | Yes | Display username |
| username_normalized | String | Yes | Unique normalized username |
| email | String | Yes | Registered email address |
| email_normalized | String | Yes | Unique normalized email |
| password_hash | String | Yes | Password hash supplied by authentication service |
| settings | Object | Yes | Embedded player preferences |
| created_at | DateTime | Yes | Account creation timestamp |

### 4.1 Player Settings

Player preferences are embedded in the user document.

| Field | Type | Default | Accepted values |
|---|---|---|---|
| microphone_sensitivity | Integer | 50 | 0–100 inclusive |
| preferred_input_method | String | voice | voice, keyboard |

New accounts receive default preferences automatically.

The microphone sensitivity default of 50 is provisional and
may be adjusted following gameplay testing.

Walking and jumping thresholds are managed by the gameplay
module independently of stored player preferences.

### 4.2 Account Constraints

- Normalized usernames must be unique.
- Normalized email addresses must be unique.
- Registration and login must use the same normalization rules.
- Password hashes must never appear in public user records.
- Players may only update their own settings.

## 5. Runs Collection

The `runs` collection stores one document per game session.

A player can have multiple game sessions. Each session belongs to
one player.

| Field | Type | Required | Description |
|---|---|---|---|
| _id | ObjectId | Yes | Unique server-issued run identifier |
| user_id | ObjectId | Yes | Reference to the owning user |
| seed | Integer | Yes | Signed 64-bit seed used to generate the level |
| rules_version | String | Yes | Gameplay rules version |
| level_id | String | Yes | Reference to the generated level |
| status | String | Yes | Active or completed |
| started_at | DateTime | Yes | Game start timestamp |
| completed_at | DateTime | On completion | Game completion timestamp |
| result | Object | On completion | Validated game results |

The current implementation accepts integer seeds from −2⁶³ through
2⁶³ − 1. Boolean values are rejected. The seed type is provisional
until Bereket confirms the game engine interface.

Both `level_id` and `rules_version` must be non-empty strings after
trimming surrounding whitespace. The database stores the trimmed values.

### 5.1 Game Results

The result object contains the following fields.

| Field | Type | Description |
|---|---|---|
| score | Integer | Validated final score |
| bananas_collected | Integer | Number of valid bananas collected |
| xp_awarded | Integer | Experience points awarded |

The backend calculates and verifies the results before calling the
persistence layer. The result dictionary must contain exactly the three
fields listed above. Each value must be an integer from 0 through
2⁶³ − 1. Missing or extra fields, booleans and out-of-range values raise
`InvalidDataError`. The numerical constraints are provisional until
Abel confirms the scoring rules.

### 5.2 Game Lifecycle

A new game session is created with status `active`.

When a game finishes, the persistence layer performs an atomic
conditional update matching the following fields:

- Run identifier
- Authenticated player identifier
- Status equal to `active`

The update stores the result, sets the completion timestamp and
changes the status to `completed` in a single operation.

### 5.3 Duplicate Submission Handling

| Scenario | Expected behavior |
|---|---|
| First valid submission | Save the result |
| Identical repeated submission | Return the existing result |
| Conflicting repeated submission | Reject the submission |
| Incorrect player ownership | Reject the submission |
| Concurrent submissions | Persist only one successful completion |

A completed run cannot be overwritten by another submission.

## 6. Player Progress

MongoDB calculates progress on demand across all completed runs owned
by the authenticated player. The history page limit does not restrict
these totals. Active runs do not contribute.

| Statistic | Calculation |
|---|---|
| `games_played` | Count of completed runs |
| `total_bananas` | Sum of `result.bananas_collected` |
| `total_xp` | Sum of `result.xp_awarded` |
| `personal_best` | Maximum `result.score` |

A player with no completed games has zero games, bananas and XP, and
`personal_best` is `None`. A completed game with a score of zero counts
as a game and can produce a personal best of `0`.

An identical completion retry returns the existing run. It adds no games,
bananas or XP and leaves the leaderboard unchanged.

## 7. Leaderboard

Each player with at least one completed run and a matching user account
appears once. MongoDB groups completed runs by `user_id` and selects
each player's highest score. A score of zero qualifies.

The current ranking uses these sort keys in order:

1. Highest personal best first.
2. For equal scores, normalized username in ascending order.
3. For any remaining ties, user ID in ascending order.

The backend developer still needs to confirm the tie-breaking policy.
The query applies the limit after ranking. It returns the display username
and personal best only. The caller can use the list position for rank.

## 8. Database Indexes

| Collection | Field | Index type |
|---|---|---|
| users | _id | Default unique |
| users | username_normalized | Unique |
| users | email_normalized | Unique |
| runs | _id | Default unique |
| runs | user_id, status, completed_at | Compound |

Additional ranking indexes will be determined according to the
final leaderboard query.

## 9. Database Module Structure

Database operations will be organized under `web-app/data/`.

| Module | Responsibility |
|---|---|
| database.py | MongoDB connection management |
| indexes.py | Database index initialization |
| users.py | Account storage and retrieval |
| settings.py | Player preference management |
| runs.py | Game session persistence and completed game history |
| validation.py | Shared validation for identifiers, session metadata, results and history limits |
| progress.py | Player statistics and aggregation |
| leaderboard.py | Player rankings |
| errors.py | Database-specific exceptions |

The application will use synchronous PyMongo operations. Repository
functions receive a database handle so that connections can be
reused and tests can operate against an isolated database.

## 10. Database Interfaces

### 10.1 Connection Management

| Function | Returns | Purpose |
|---|---|---|
| create_client() | MongoClient | Initialize an environment-configured client |
| get_database(client) | Database | Retrieve the configured database |
| close_client(client) | None | Release client resources during shutdown |
| ensure_indexes(db) | None | Create required indexes if missing |

The application should reuse the MongoClient throughout its
lifecycle. Index initialization must be safe to run multiple times.

### 10.2 User Accounts

```python
create_user(db, username, email, password_hash)
get_user_by_id(db, user_id)
require_user_exists(db, user_id)
get_auth_user_by_username(db, username)
get_auth_user_by_email(db, email)
```

| Function | Return value |
|---|---|
| create_user | Created public user record |
| get_user_by_id | Public user record or None |
| require_user_exists | Returns `None` on success or raises `UserNotFoundError` for a missing account |
| get_auth_user_by_username | Authentication record or None |
| get_auth_user_by_email | Authentication record or None |

Account creation applies default player settings and generates
the creation timestamp.

Username and email normalization must use shared normalization
logic during registration and lookup.

Public user records contain the user ID, username, settings
and creation timestamp.

Authentication records include the password hash and are restricted
to internal authentication operations.

### 10.3 Player Settings

```python
get_settings(db, user_id)
update_settings(db, user_id, settings_patch)
```

- `get_settings` returns the player's preferences or None
  if the account does not exist.
- `update_settings` returns the updated preferences.
- Partial updates preserve unspecified preferences.
- Multiple preferences can be updated atomically.
- Empty updates and unsupported fields raise InvalidDataError.
- Invalid sensitivity values and input methods raise InvalidDataError.
- Updating a nonexistent account raises UserNotFoundError.
- Unexpected database failures raise DataStoreError.

The backend supplies the authenticated player's identifier.
Only preference fields may be modified through this interface.

Example partial update:

```python
update_settings(db, user_id, {"microphone_sensitivity": 75})
```

This update preserves the player's existing input method.

### 10.4 Game Sessions

```python
create_run(db, user_id, seed, rules_version, level_id)
get_run(db, run_id, user_id)
complete_run(db, run_id, user_id, result)
get_game_history(db, user_id, limit=20)
```

The backend supplies the authenticated player's `user_id`. Both
`user_id` and `run_id` must be BSON `ObjectId` values. Invalid identifiers
raise `InvalidDataError`.

#### Creating and retrieving sessions

`create_run` verifies that the account exists and raises
`UserNotFoundError` if it does not. It validates the metadata in
Section 5 and returns the newly stored run with a unique `_id`,
an `active` status and a UTC `started_at` timestamp. The document
has no `result` or `completed_at` until completion.

`get_run` returns the full session only when both identifiers match.
It returns `None` for a missing session or one owned by another player.

#### Completing a session

The backend passes the three validated values together in one dictionary.

```python
result = {
    "score": 150,
    "bananas_collected": 10,
    "xp_awarded": 100,
}

completed_run = complete_run(db, run_id, user_id, result)
```

`complete_run` checks the result against Section 5.1 and applies the
atomic update in Section 5.2. The first successful call returns the
completed run. An identical retry returns the stored run with the original
completion timestamp. A different result for the same completed session
raises `RunConflictError`. A missing or unowned run raises `RunNotFoundError`.

#### Retrieving game history

`get_game_history` returns a list of the player's completed sessions,
ordered by `completed_at` from newest to oldest. Active sessions are
excluded. If no completed sessions match the user ID, the function
returns `[]` without checking whether the account exists.

The default limit is 20. The function accepts integers from 1 through
100 inclusive and raises `InvalidDataError` for invalid limits, including
booleans.

Each entry contains `_id`, `level_id`, `rules_version`, `started_at`,
`completed_at` and `result`. The `user_completed_runs` compound index
supports filtering by owner and status and sorting by completion time.

### 10.5 Player Progress

```python
get_player_progress(db, user_id)
```

The backend passes the authenticated player's BSON `ObjectId`.
The function uses `require_user_exists` before aggregating the runs.
An invalid ID raises `InvalidDataError`. A valid ID with no matching
account raises `UserNotFoundError`.

Example for a player with three completed games:

```json
{
  "games_played": 3,
  "total_bananas": 60,
  "total_xp": 500,
  "personal_best": 500
}
```

Example for a player with no completed games:

```json
{
  "games_played": 0,
  "total_bananas": 0,
  "total_xp": 0,
  "personal_best": null
}
```

### 10.6 Leaderboard

```python
get_leaderboard(db, limit=20)
```

Returns up to `limit` players in the order defined in Section 7.
The default is 20. The limit must be an integer from 1 through 100
inclusive. Booleans and other invalid values raise `InvalidDataError`.
The function returns `[]` when no players qualify.

Example with two equal high scores:

```json
[
  {"username": "Abel", "personal_best": 500},
  {"username": "Biniam", "personal_best": 500},
  {"username": "Rayyan", "personal_best": 350}
]
```

Both aggregation functions raise `DataStoreError` if MongoDB fails
while running the query or reading the results.

## 11. Error Handling

Database operations will expose consistent exceptions that the
backend can translate into appropriate HTTP responses.

| Exception | Condition |
|---|---|
| DuplicateUserError | Username or email already exists |
| UserNotFoundError | A required player account does not exist |
| RunNotFoundError | Run does not exist or belongs to another player |
| RunConflictError | Completed run receives conflicting results |
| InvalidDataError | Unsupported values or invalid data types |
| DataStoreError | Unexpected database operation failure |

Ordinary unsuccessful lookup operations return None where
specified in Section 10.

Database connection failures must remain distinguishable from
missing records.

Internal database errors and credentials must never be exposed
in public API responses.

## 12. Database Configuration and Deployment

MongoDB will run as a dedicated Docker container alongside the
web application and game engine.

The proposed production environment uses a DigitalOcean Droplet
running Docker Compose.

### 12.1 Environment Configuration

| Variable | Purpose |
|---|---|
| MONGO_HOST | MongoDB service hostname |
| MONGO_PORT | MongoDB connection port |
| MONGO_DB_NAME | Application database name |
| MONGO_USERNAME | Application database username |
| MONGO_PASSWORD | Application database password |

The repository will include an .env.example file containing
dummy configuration values.

Actual credentials must be supplied through local environment
configuration or secure deployment configuration.

### 12.2 Networking and Persistence

- MongoDB communicates with the web application over an internal
  Docker network.
- The MongoDB service hostname is proposed as `mongodb`.
- MongoDB authentication must be enabled.
- The application uses a dedicated database account with limited
  permissions.
- The production database port must not be publicly exposed.
- A named Docker volume preserves database records across
  container restarts and recreation.

## 13. Testing Requirements

Database tests must use an isolated test database.

Testing will cover:

- Database connection and failure handling.
- Repeated index initialization.
- Duplicate username and email prevention.
- Account retrieval and password hash exclusion.
- Player settings validation.
- Game session ownership.
- Atomic game completion and duplicate submissions.
- Progress totals across completed games and exclusion of active runs.
- Missing accounts, empty progress and completed games with zero scores.
- Repeated submissions leaving progress and rankings unchanged.
- One leaderboard entry per player, tie-breaking and limit validation.
- Exclusion of private account fields from leaderboard results.
- Data isolation between player accounts.
- Persistence across container restarts.

Production data must never be used for destructive testing.

## 14. Pending Integration Decisions

The following decisions still need team confirmation. Sections 4 and 5
document the values currently used where a decision is provisional.

| Decision | Coordination |
|---|---|
| Final microphone sensitivity default following gameplay testing | Rayyan |
| Game seed and level identifier types | Bereket |
| Score, banana count and XP validation rules | Abel |
| Leaderboard ranking and tie-breaking | Abel |
| Authentication lookup requirements | Abel |
| Docker Compose service names | Abel and Bereket |