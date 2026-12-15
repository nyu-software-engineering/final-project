# Final Project

An exercise to put to practice software development teamwork, subsystem communication, containers, deployment, and CI/CD pipelines. See [instructions](./instructions.md) for details.

<!-- TODO: badge URLs assume the subsystem workflows are named game-logic.yml and web-app.yml; update if they're named differently -->
[![Game Logic CI/CD](https://github.com/software-students-fall2026/final-project-durable-dinos/actions/workflows/game-logic.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-durable-dinos/actions/workflows/game-logic.yml)
[![Web App CI/CD](https://github.com/software-students-fall2026/final-project-durable-dinos/actions/workflows/web-app.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-durable-dinos/actions/workflows/web-app.yml)
[![Lint](https://github.com/software-students-fall2026/final-project-durable-dinos/actions/workflows/lint.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-durable-dinos/actions/workflows/lint.yml)

# Durable Dinos Farm 🌱🐛

A turn-based farming game you play in the browser. You start with a small 3×3 field, a handful of coins, and a 30-day season. Each day you spend energy to plant crops, harvest them when they're ripe, and swat the bugs that keep showing up and spreading across your field. When the season ends, you enter your initials and your score goes on the high-score board.

<!-- TODO: add the live link once it's deployed -->
**Play it online:** _coming soon_

## How to play

- **Plant** a crop on an empty plot (costs coins and energy). Crops grow one stage per day.
- **Harvest** a ripe crop for coins and points. Don't wait too long: a ripe crop that isn't harvested by the end of the day rots.
- **Swat** bugs for points. A bug stops a crop from growing, blocks planting and harvesting on that plot, and costs you points if it's still on a ripe crop at the end of the day.
- **End the day** to grow crops, let bugs spread to nearby plots, and refill your energy. New bugs start appearing after day 2.
- Spend coins on **upgrades** to raise your max energy or expand the field (up to 5×5).
- After day 30 the season is over, and you can save your score with three initials. Top scores show up on the **Leaderboard** page.

All game numbers (costs, rewards, season length) live in [`game-logic/config.py`](game-logic/config.py).

## Architecture

The system is three containers that talk to each other:

| Subsystem | Folder | What it does | Container image |
| --- | --- | --- | --- |
| **Game logic** | [`game-logic/`](game-logic) | Python/Flask API that holds the game rules (planting, bugs, end of day, upgrades) and saves game data to MongoDB | <!-- TODO --> [Docker Hub](https://hub.docker.com/) |
| **Web app** | [`web-app/`](web-app) | Flask site with the playable farm and high scores | <!-- TODO --> [Docker Hub](https://hub.docker.com/) |
| **Database** | — | MongoDB that stores games and high scores | [`mongo`](https://hub.docker.com/_/mongo) (official image) |

## Team

<!-- TODO: fill in the GitHub usernames -->
- [Angelina](https://github.com/USERNAME)
- [Anthony](https://github.com/USERNAME)
- [Daran Tung](https://github.com/USERNAME)
- [Sara Herschmann](https://github.com/saramhersch)
- [Tristan](https://github.com/Trisolis)

## Running the project

### Option 1: Docker (recommended, any platform)

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/macOS) or Docker Engine with the Compose plugin (Linux).

1. Clone the repo:

   ```bash
   git clone https://github.com/software-students-fall2026/final-project-durable-dinos.git
   cd final-project-durable-dinos
   ```

2. Create your `.env` file from the example (see [Environment variables](#environment-variables)):

   ```bash
   cp .env.example .env        # macOS / Linux
   copy .env.example .env      # Windows (Command Prompt)
   ```

3. Build and start all three containers:

   ```bash
   docker compose up --build
   ```

4. Open <!-- TODO: confirm port matches docker-compose.yml --> [http://localhost:5000](http://localhost:5000) to play.

To stop everything, press `Ctrl+C`, then run `docker compose down`. Add `-v` (`docker compose down -v`) to also wipe the database.

### Option 2: Run each part locally (for development)

You need Python 3.12 and [pipenv](https://pipenv.pypa.io/) (`pip install pipenv`). You also need MongoDB running, either [installed locally](https://www.mongodb.com/try/download/community) or in Docker:

```bash
docker run --name mongodb -d -p 27017:27017 mongo
```

In your `.env`, switch the hosts to `localhost` (the comments in `.env.example` show the exact values).

Start the game-logic API in one terminal:

```bash
cd game-logic
pipenv install --dev
pipenv run python app.py      # runs on http://localhost:5001
```

Start the web app in a second terminal:

```bash
cd web-app
pipenv install --dev
pipenv run python app.py      # runs on http://localhost:5000
```

Then open [http://localhost:5000](http://localhost:5000).

## Environment variables

Secrets aren't committed. Copy `.env.example` to `.env` in the project root and fill in the values:

| Variable | What it's for | Value in Docker | Value when running locally |
| --- | --- | --- | --- |
| `MONGO_URI` | MongoDB connection string | `mongodb://mongodb:27017/farmgame` | `mongodb://localhost:27017/farmgame` |
| `GAME_API_URL` | Where the web app finds the game-logic API | `http://game-logic:5001` | `http://localhost:5001` |
| `SECRET_KEY` | Signs the web app's session cookies | any long random string | any long random string |
| `FLASK_DEBUG` | Turns on Flask debug mode | `0` | `1` |

To generate a `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

The real `.env` used for the deployed version was sent to the course admins separately.

## Starter data

No starter data is needed. The game creates its own database and collections the first time it saves a game or score, so an empty MongoDB works.

## Running tests

Each subsystem has its own tests (pytest, 80%+ coverage). From inside `game-logic/` or `web-app/`:

```bash
pipenv install --dev
pipenv run pytest --cov=. --cov-report=term-missing
```

Format and lint before opening a pull request (CI checks both):

```bash
pipenv run black .
pipenv run pylint --recursive=y .
```

## Contributing

See [`instructions.md`](instructions.md) for the assignment. Team workflow: branch off `main` (`feature/...`, `fix/...`, `docs/...`), open a pull request into this repo's `main`, and have a teammate review it before merging.