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
| Game history and progress aggregation | Biniam |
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

| Field | Type | Description |
|---|---|---|
| microphone_sensitivity | Number | Microphone sensitivity |
| preferred_input_method | String | Voice or keyboard input |

The sensitivity range and default values will be agreed with the
gameplay developer.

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
| seed | TBD | Yes | Seed used to generate the level |
| rules_version | String | Yes | Gameplay rules version |
| level_id | String | Yes | Reference to the generated level |
| status | String | Yes | Active or completed |
| started_at | DateTime | Yes | Game start timestamp |
| completed_at | DateTime | On completion | Game completion timestamp |
| result | Object | On completion | Validated game results |

The seed type will follow the game engine's agreed interface.

### 5.1 Game Results

The result object contains the following fields.

| Field | Type | Description |
|---|---|---|
| score | Integer | Validated final score |
| bananas_collected | Integer | Number of valid bananas collected |
| xp_awarded | Integer | Experience points awarded |

The backend calculates and validates these values before passing
them to the persistence layer.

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

Player progress is calculated from completed runs belonging to
the requested player.

| Statistic | Calculation |
|---|---|
| games_played | Count of completed runs |
| total_bananas | Sum of result.bananas_collected |
| total_xp | Sum of result.xp_awarded |
| personal_best | Maximum result.score |

An existing player with no completed games receives zero for
all totals and `None` for personal_best.

A nonexistent player raises UserNotFoundError.

## 7. Leaderboard

The proposed leaderboard ranks players by their highest completed
game score. Each player appears once.

The ranking order and tie-breaking rules will be finalized with
the backend developer.

Only public player information may be displayed.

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