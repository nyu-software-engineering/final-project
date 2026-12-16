# Final Project

[![game-engine](https://github.com/software-students-fall2026/final-project-vdyl/actions/workflows/game-engine.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-vdyl/actions/workflows/game-engine.yml) [![web](https://github.com/software-students-fall2026/final-project-vdyl/actions/workflows/web.yml/badge.svg)](https://github.com/software-students-fall2026/final-project-vdyl/actions/workflows/web.yml)

Docker Hub:
[Web](https://hub.docker.com/r/thenice28/poker-game-web)
[Engine](https://hub.docker.com/r/thenice28/poker-game-engine)
[Arena](https://hub.docker.com/r/thenice28/poker-arena)

A poker bot arena simulator. Each bot plays against other bots, and the results are displayed in a web UI.

## Team

- [Veer Pratap Singh](https://github.com/sing1179)
- [Yusef Moustafa](https://github.com/YusefMoustafa)
- [Denise Koswara](https://github.com/denisekos)
- [Levi Gilbert-Adler](https://github.com/9021007)
- [Monica Lee](https://github.com/monica9482)

## Subsystem 1: Game engine

Plays no-limit Texas hold'em between bots and returns the results. A bot is just eight sliders (see [contracts](docs/contracts.md#bot)); the engine turns them into decisions, plays the hands, and reports chips won and how each bot played.

### API

| method | path | returns |
|---|---|---|
| GET | `/health` | `{"status": "ok"}` |
| GET | `/presets` | six ready-made bots |
| POST | `/play` | plays a match; request and response in [contracts](docs/contracts.md#post-play) |

Errors always come back as `{"error": "..."}`. The same request with the same seed always gives the same response.

### How a bot decides

- **Hand strength:** preflop uses the Chen formula; after the flop a seeded Monte Carlo simulation estimates equity against the players still in.
- **Lines from sliders:** tightness and pot odds set the line to continue, aggression sets the line to raise, bet size sets how much.
- **Adjustments:** late position, chips already invested, a chance to bluff, tilt after recent losses, and a read on how often opponents fold or raise.

Every action in a hand history carries a short reason, e.g. `strength 0.71 over raise line 0.49, raising to 120`.

### Run the game engine

Needs Python 3.12+. No environment variables or database.

```
cd game-engine
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
flask --app app run --port 5001
```

With Docker (from the repo root):

```
docker build -t poker-game-engine game-engine
docker run --rm -p 5001:5001 poker-game-engine
```

Try a match (from the repo root):

```
curl -X POST localhost:5001/play -H "Content-Type: application/json" -d @docs/examples/play-request.json
```

A heads-up match of 200 hands takes a few seconds; keep matches to a few hundred hands per call.

### Game engine tests and lint

```
cd game-engine
python -m pytest --cov=app --cov=engine --cov-report=term-missing
black --check .
pylint app.py engine tests
```

## Subsystem 2: Web UI:

The web UI displays the leaderboard, as well as a head-to-head and match view. It is a Python Flask app that communicates with the database (MongoDB) and the game enigne.


## Subsystem 3: Database:

The database used in this project is MongoDB. It stores the leaderboard and other data.

## 

CI runs all three on every push and pull request to `main`, then builds the image and pushes it to Docker Hub on merge.