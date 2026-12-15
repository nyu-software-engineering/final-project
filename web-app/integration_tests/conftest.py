"""Run a disposable MongoDB project exclusively for this pytest session."""

import os
import secrets
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest

from data import database
from data.indexes import ensure_indexes
from data.users import create_user

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session", name="mongo_stack")
def fixture_mongo_stack(tmp_path_factory):
    """Generate fresh credentials and restrict all Compose calls to this project."""
    if os.getenv("RUN_MONGO_TESTS") != "1":
        pytest.skip("Set RUN_MONGO_TESTS=1 to start the isolated test database")

    project = f"mm27-{uuid4().hex}"
    empty_env = tmp_path_factory.mktemp("compose") / "empty.env"
    empty_env.touch()
    password = secrets.token_hex(24)

    def compose(*args):
        command = [
            "docker",
            "compose",
            "--project-name",
            project,
            "--env-file",
            str(empty_env),
            "--file",
            str(ROOT / "compose.test.yaml"),
            *args,
        ]
        return subprocess.run(
            command, cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE
        ).stdout.strip()

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("MM27_ADMIN", secrets.token_hex(24))
        patch.setenv("MM27_PASSWORD", password)
        patch.setenv("PYTHON_DOTENV_DISABLED", "1")
        patch.setenv("MONGO_HOST", "127.0.0.1")
        patch.setenv("MONGO_DB_NAME", "monkey_mayhem_test")
        patch.setenv("MONGO_USERNAME", "test_player")
        patch.setenv("MONGO_PASSWORD", password)

        def start(*options):
            compose("up", "-d", "--wait", "--wait-timeout", "90", *options)
            host, port = compose("port", "test-mongo", "27017").rsplit(":", 1)
            assert host == "127.0.0.1" and port.isdigit()
            start.port = port
            patch.setenv("MONGO_PORT", port)

        print(f"Temporary Compose project {project}")
        try:
            start()
            yield start
        finally:
            compose("down", "--volumes")


@pytest.fixture(name="db")
def fixture_database(mongo_stack):
    """Reset only this session's test collections before each test."""
    assert os.environ["MONGO_PORT"] == mongo_stack.port
    with database.create_client() as client:
        store = database.get_database(client)
        assert store.name == "monkey_mayhem_test"
        store.runs.delete_many({})
        store.users.delete_many({})
        ensure_indexes(store)
        yield store


@pytest.fixture(name="player")
def fixture_player(db):
    """Create a player with a synthetic hash placeholder."""
    return create_user(db, "Ada", "ada@example.com", "test-hash")["_id"]
