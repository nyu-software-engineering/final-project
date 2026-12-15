# MongoDB integration tests

Run from the repository root with Docker Compose and the web app's development
dependencies installed in the active Python environment.

```sh
cd web-app
python -m pytest tests/ -q
RUN_MONGO_TESTS=1 python -m pytest integration_tests/ -v -s
```

The second command requires Docker with Compose supporting up --wait.
It starts a unique mm27 project using compose.test.yaml, a loopback port
assigned by Docker and generated test credentials. It reuses mongodb/init.js.
The application stack can stay up. No application environment file is needed.
The first run may download mongo:8.0.16.

Each test starts with empty users and runs collections in the disposable database.
The recreation test replaces the test container and checks the same player ID
and preferences using the retained named volume. Session teardown removes only
the temporary project and its volumes. If forcibly interrupted, use docker
compose ls to identify the printed mm27 project before cleaning up its resources.
The normal web unit-test command does not collect this directory.
The integration tests skip without the opt-in flag.
