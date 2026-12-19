# Digital Descent

[![Frontend CI/CD](https://github.com/sallyhegab/final-project-team-project-5/actions/workflows/frontend.yml/badge.svg?branch=main)](https://github.com/sallyhegab/final-project-team-project-5/actions/workflows/frontend.yml)
[![Backend CI/CD](https://github.com/sallyhegab/final-project-team-project-5/actions/workflows/backend.yml/badge.svg?branch=main)](https://github.com/sallyhegab/final-project-team-project-5/actions/workflows/backend.yml)

Digital Descent is a browser-based computer science trivia game. Players answer
seven questions to travel deeper into a computer, from Hardware through Memory
and Network to the Computer Core. Rarer answers earn more points, and each
point takes the player another 10 meters down.

**[Play Digital Descent on DigitalOcean](https://45.55.89.36:8081/)**

> **Local setup**
> Docker Compose starts MongoDB only. You can run the frontend and backend
> separately. Authenticated gameplay requires shared-origin routing, which
> is configured on the deployed site.

## Team

- [Selma Nahas](https://github.com/berrizy)
- [Sally Hegab](https://github.com/sallyhegab)
- [Leslie Sampaney](https://github.com/Leslie-Sampaney)
- [Mikihiro Osada](https://github.com/mosada2515)
- [Belle Mbaezue](https://github.com/nonyembaezue)

## Components and Docker Hub images

| Component | Purpose | Docker Hub |
| --- | --- | --- |
| [Frontend](./frontend/) · [Dockerfile](./frontend/Dockerfile) | Flask serves the game, login, leaderboard, and player statistics pages on port 5000. | [lesliesampaney/cs-krillion-frontend](https://hub.docker.com/r/lesliesampaney/cs-krillion-frontend) |
| [Backend](./backend/) · [Dockerfile](./backend/Dockerfile) | The Flask API handles authentication, gameplay, scores, and rankings on port 5001. | [lesliesampaney/cs-krillion-backend](https://hub.docker.com/r/lesliesampaney/cs-krillion-backend) |
| [MongoDB](./docker-compose.yml) | PyMongo stores accounts, login sessions, game sessions, and turn deadlines in MongoDB. | [Official MongoDB image](https://hub.docker.com/_/mongo) · `mongo:7` |

Both Dockerfiles use `python:3.13-slim`, run as a non-root user, and accept
a `PORT` override. The frontend checks `/` and the backend checks `/health`.
To build the images locally from the repository root, use these local tags.

```sh
docker build -t digital-descent-frontend frontend
docker build -t digital-descent-backend backend
```

On DigitalOcean, the `digital-descent` Compose project uses `deploy/compose.yaml`
with the droplet's `deploy/mongo.yaml` override. Nginx serves HTTPS on port
8081 and forwards requests to the frontend on `127.0.0.1:8101` and the backend
on `127.0.0.1:8102`. Lego uses port 443 for certificate renewal. MongoDB stays
on a private network. Keep `AUTH_SESSION_KEY` outside Git and leave
`AUTH_LOCAL_DEV` unset. Use disposable accounts for this Flask demo.

After deployment, check that `/` and `/api/auth/session` return 200 over HTTPS
and that `/api/sessions/stats` returns 401 when signed out. For rollback,
disable only the game’s Nginx site and port 8081 access, validate Nginx
before reloading, and stop only `digital-descent`. Preserve its database
volume and verify HobbyHub still responds.

## Getting started

Install Git and Python 3.10 or newer for local development. To run MongoDB,
install Docker Desktop on Windows or macOS, or Docker Engine with the Compose
plugin on Linux. Start Docker before running the database commands.

### 1. Clone the repository

Run these commands in Terminal, PowerShell, or Command Prompt. Run the remaining
commands from the repository root.

```sh
git clone https://github.com/software-students-fall2026/final-project-team-project-5.git
cd final-project-team-project-5
```

### 2. Configure the backend

The backend reads process environment variables. [env.example](./env.example)
lists the database defaults only. Copying it to `.env` does not export those
values. The local setup below uses the defaults and requires no file.

| Variable | Local configuration |
| --- | --- |
| `MONGO_URI` | Defaults to `mongodb://localhost:27017` for Python running on the host. |
| `MONGO_DB_NAME` | Defaults to `cs_krillion`. |
| `PUBLIC_ORIGIN` | Required. Use the exact browser origin, including any nondefault port, without a path or trailing slash. |
| `AUTH_SESSION_KEY` | Required. Generate from at least 32 random bytes and keep private. |
| `AUTH_LOCAL_DEV` | Set to `1` to allow HTTP on `localhost` or `127.0.0.1`. |
| `HOST` | Defaults to `127.0.0.1`. The backend container uses `0.0.0.0`. |
| `PORT` | Defaults to `5001` for the backend. |

Step 5 supplies the local authentication settings. For production, use HTTPS,
leave `AUTH_LOCAL_DEV` unset, and share one private key across backend workers.
Keep secrets out of Git and frontend code. See [Authentication](./backend/AUTHENTICATION.md).

### 3. Start MongoDB

```sh
docker compose up -d mongo
docker compose ps
```

Once the service is healthy, check that MongoDB responds.

```sh
docker compose exec mongo mongosh --quiet --eval "db.adminCommand('ping').ok"
```

A result of `1` means the database responded. The local service listens on
`127.0.0.1:27017` and stores data in the `mongo-data` volume.

The local database requires no credentials. The game engine includes its
[question catalog](./backend/game_engine/catalog.py), so no starter data
import is required for a fresh database.

### 4. Install Python dependencies

Create and activate a virtual environment using the commands for your shell.

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows Command Prompt**

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
```

With the environment active, install both sets of dependencies on any platform.

```sh
python -m pip install -r frontend/requirements.txt -r backend/requirements.txt
```

### 5. Start the backend

After MongoDB is healthy, run the following commands in the active Python
environment. These examples use the frontend preview origin and generate
a temporary key for this terminal. A new key invalidates existing logins.

**macOS or Linux**

```sh
export PUBLIC_ORIGIN=http://127.0.0.1:5000
export AUTH_LOCAL_DEV=1
export AUTH_SESSION_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python -m backend.app
```

**Windows PowerShell**

```powershell
$env:PUBLIC_ORIGIN = "http://127.0.0.1:5000"
$env:AUTH_LOCAL_DEV = "1"
$env:AUTH_SESSION_KEY = python -c "import secrets; print(secrets.token_hex(32))"
python -m backend.app
```

**Windows Command Prompt**

```bat
set "PUBLIC_ORIGIN=http://127.0.0.1:5000"
set "AUTH_LOCAL_DEV=1"
for /f %K in ('python -c "import secrets; print(secrets.token_hex(32))"') do @set "AUTH_SESSION_KEY=%K"
python -m backend.app
```

Open [the health endpoint](http://127.0.0.1:5001/health). The API returns
HTTP 200 when MongoDB responds and HTTP 503 when it is unavailable.

### 6. Preview the frontend

In a second terminal, open the repository root and activate the same virtual
environment using step 4. Run the frontend on port 5000.

```sh
python -m flask --app frontend.app run --port 5000
```

| Page | Purpose |
| --- | --- |
| [Home](http://127.0.0.1:5000/) | Start a descent after signing in. |
| [Login](http://127.0.0.1:5000/login) | Register or sign in. |
| [Leaderboard](http://127.0.0.1:5000/leaderboard) | View rankings. |
| [Player statistics](http://127.0.0.1:5000/player-stats) | View personal statistics and game history. |

The browser requests `/api/auth/*` and `/api/sessions/*` from the same origin
as the pages. Running the two servers on separate ports lets you preview the
pages. On DigitalOcean, Nginx routes `/api/*` to the backend and pages and
static files to the frontend under one HTTPS origin.

Registration accepts public usernames of 3–24 ASCII letters, digits, or
underscores and passwords of 15–128 characters. Usernames appear on the leaderboard.

### 7. Stop local services

Press **Ctrl+C** in each server terminal and run `deactivate` in each.
From the repository root, stop MongoDB while preserving its volume.

```sh
docker compose down
```

## Testing

Run these commands from the repository root with the Python environment active.

**Backend**

```sh
python -m unittest discover -s tests -v
```

The [backend tests](./tests/) include simulated gameplay. With local MongoDB
running, set `RUN_GAME_MONGO=1`, `RUN_AUTH_MONGO=1`, or `RUN_DEADLINE_MONGO=1`
in the test terminal before running the suite to enable the corresponding
database checks.

**Frontend**

The Python tests require pytest. The JavaScript tests require Node.js with
the built-in test runner.

```sh
python -m pip install pytest
python -m pytest frontend
node --test frontend/tests/*.test.js
```

## GitHub Actions releases

[Frontend](.github/workflows/frontend.yml) and [backend](.github/workflows/backend.yml)
run independently for every pull request into `main` and every push to `main`.
Both use Python 3.13 and enforce 80% coverage including branches. Frontend
also runs Node.js 22 tests. Pull requests build images without release secrets.
After tests pass on a push to this team's `main`, each release builds its
Dockerfile with its subsystem directory as context, publishes a commit SHA
tag and deploys that exact digest. A superseded commit skips deployment.

### Configuration for the deployment owner

Protect `main` with teammate review and require both test jobs. Restrict the
GitHub Actions `production` environment to `main`. A human must configure
these environment settings in GitHub before the first release. Keep values
out of Git, transcripts and workflow logs.

| Setting | Kind | Purpose |
| --- | --- | --- |
| `FRONTEND_IMAGE`, `BACKEND_IMAGE` | Variables | Two distinct Docker Hub repositories in `namespace/repository` form, without registry or tag |
| `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN` | Secrets | Docker Hub account and token with push access to both repositories |
| `DO_HOST`, `DO_PORT`, `DO_USER` | Secrets | Droplet DNS name or IPv4 address, SSH port and deployment account |
| `DO_SSH_KEY` | Secret | Dedicated noninteractive SSH private key with matching public key installed on the droplet |
| `DO_KNOWN_HOSTS` | Secret | Independently verified SSH known_hosts entry for that host and port |
| `DO_PROJECT_DIR` | Secret | Absolute existing remote project root containing `deploy/`, using letters, digits, slash, dot, dash or underscore |

Confirm the droplet architecture matches the Linux x86-64 runner. The SSH
account needs Bash, `flock`, Docker access, Compose v2 with `--wait` support
and pull access to both repositories. Configure private image pulls on the
droplet separately. The runner needs SSH connectivity to the specified port.

This updates an existing deployment. Confirm the host has the reviewed
`deploy/compose.yaml`, the **server-only** `deploy/mongo.yaml`, and working
Compose interpolation for `MONGO_URI` and the existing `AUTH_SESSION_KEY`
when invoked noninteractively from `deploy/`. Keep the current key, private
MongoDB network and volume, TLS site and matching `PUBLIC_ORIGIN`. Confirm
the override preserves both service names and Dockerfile health checks.

The [release script](.github/scripts/release.sh) locks the same remote
`deploy/` directory for both workflows. It supplies a single image override
through stdin and waits for only that service to become healthy. It never
rewrites the host files, restarts dependencies or reloads Nginx. If a health
check fails, inspect that service and restore its last healthy digest before
retrying. Use the HTTPS checks above after deployment.

## Pending release steps

- Add both Docker Hub links once the team confirms the repository names.
- Document full application startup and verify from a fresh clone that a player can sign in, finish a game, and see the saved score.

## AI usage report

[Digital Descent AI usage report](./ai/report.md) — Pending publication.
