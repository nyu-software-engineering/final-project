# Monkey Mayhem — Docker Compose Setup

## Overview

Monkey Mayhem uses Docker Compose to run three containerized
services together.

| Service | Container port | Host access |
|---|---|---|
| Web application | 5000 | http://localhost:8080 |
| Game engine | 5001 | Internal only |
| MongoDB | 27017 | Internal only |

All services communicate through a shared Docker network.

## Prerequisites

- Docker Desktop or Docker Engine
- Docker Compose v2 or later
- Git

Verify the installation:

```bash
docker --version
docker compose version
docker ps
```

## Environment configuration

From the repository root, create a local environment file:

```bash
cp .env.example .env
```

Skip this command if an existing `.env` file is already configured.

Configure the following variables inside `.env`.

| Variable | Purpose |
|---|---|
| APP_ENV | Application environment |
| SECRET_KEY | Flask session signing key |
| MONGO_INITDB_ROOT_USERNAME | MongoDB administrator username |
| MONGO_INITDB_ROOT_PASSWORD | MongoDB administrator password |
| MONGO_DB_NAME | Application database name |
| MONGO_USERNAME | Application database username |
| MONGO_PASSWORD | Application database password |

Use separate administrator and application credentials.

A random secret can be generated using:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Generate a different value for each password and secret key.

Never commit the `.env` file or share real credentials.

## Starting the application

Validate the Compose configuration:

```bash
docker compose config --quiet
```

Build and start all services:

```bash
docker compose up --build -d --wait
```

Check container status:

```bash
docker compose ps
```

All three services should report a healthy status.

Open the application at:

http://localhost:8080

## Service communication

The web application connects to the other services using
Docker Compose service names.

| Service | Internal address |
|---|---|
| MongoDB | mongodb:27017 |
| Game engine | http://game-engine:5001 |

MongoDB and the game engine do not publish ports to the host.

## Database initialization

MongoDB uses the official `mongo:8.0.16` image.

The initialization script at `mongodb/init.js` creates a
dedicated database user with read and write permissions
restricted to the application database.

The application initializes its required database indexes
through the existing data access layer.

Initialization runs when MongoDB starts with an empty data
volume. Changing credentials in `.env` does not automatically
update users in an existing database.

## Health checks

| Service | Verification |
|---|---|
| MongoDB | Authenticated database access and ping |
| Game engine | HTTP GET /health |
| Web application | HTTP GET /ready |

The web application starts after MongoDB and the game engine
report healthy statuses.

Verify the web application:

```bash
curl -fsS http://localhost:8080/health
curl -fsS http://localhost:8080/ready
```

## Persistent storage

MongoDB stores its data in the named volume `mongodb_data`,
mounted at `/data/db`.

Player accounts, preferences and completed game sessions
remain available when containers are recreated using the
same volume.

Stop and remove containers while preserving database data:

```bash
docker compose down
```

Recreate the containers:

```bash
docker compose up -d --wait
```

Do not use `docker compose down -v` unless intentionally
deleting the database volume and its contents.

Persistent volumes do not replace database backups.

## Useful commands

View service status:

```bash
docker compose ps
```

View recent logs:

```bash
docker compose logs --tail=50
```

View logs for an individual service:

```bash
docker compose logs --tail=50 web-app
docker compose logs --tail=50 game-engine
docker compose logs --tail=50 mongodb
```

Rebuild after source code changes:

```bash
docker compose up --build -d --wait
```

Stop containers without removing them:

```bash
docker compose stop
```

Start previously stopped containers:

```bash
docker compose start
```

## Deployment configuration

The Compose configuration supports prebuilt application
images through two optional environment variables.

| Variable | Purpose |
|---|---|
| WEB_APP_IMAGE | Published web application image |
| GAME_ENGINE_IMAGE | Published game engine image |

Local development uses images built from the repository's
Dockerfiles by default.

Deployment environments can specify published Docker Hub
images and start the services without rebuilding them.

```bash
docker compose pull
docker compose up -d --no-build --wait
```

Production deployments must provide production credentials,
a persistent database volume and a stable Flask secret key.

Set `APP_ENV=production` and configure HTTPS access through
a reverse proxy or equivalent deployment infrastructure.

## Troubleshooting

### Web application fails to start

Verify that port 8080 is available and that all required
environment variables are configured.

### MongoDB authentication fails

Verify that the configured application credentials match
the user created during initial database initialization.

### A service reports an unhealthy status

Inspect the relevant service logs and verify its dependencies
are running.

### Changes are not visible

Rebuild the application images before restarting the services.