"""Tests for the procedural level generation API."""

import pytest

from app import app


def test_generate_level_success():
    """A valid seed returns a generated level."""
    response = app.test_client().get("/api/levels?seed=42")

    assert response.status_code == 200
    assert response.is_json

    data = response.get_json()

    assert data["seed"] == 42
    assert data["level_id"] == "level-1-42"
    assert len(data["platforms"]) == 5
    assert len(data["hazards"]) == 2
    assert "spawn" in data
    assert "finish_x" in data
    assert "bananas" in data


def test_same_seed_returns_same_level():
    """Repeated requests with the same seed are deterministic."""
    client = app.test_client()

    first = client.get("/api/levels?seed=42")
    second = client.get("/api/levels?seed=42")

    assert first.get_json() == second.get_json()


def test_different_seeds_return_different_levels():
    """Different seeds produce different layouts."""
    client = app.test_client()

    first = client.get("/api/levels?seed=42").get_json()
    second = client.get("/api/levels?seed=123").get_json()

    assert first["platforms"] != second["platforms"]


def test_missing_seed_returns_400():
    """A seed is required."""
    response = app.test_client().get("/api/levels")

    assert response.status_code == 400
    assert "error" in response.get_json()


@pytest.mark.parametrize(
    "seed",
    ["hello", "1.5", "true", str(2**63), str(-(2**63) - 1)],
)
def test_invalid_seed_returns_400(seed):
    """Invalid seeds must not crash the API."""
    response = app.test_client().get(
        "/api/levels",
        query_string={"seed": seed},
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


@pytest.mark.parametrize("seed", [str(-(2**63)), "0", str(2**63 - 1)])
def test_valid_seed_boundaries(seed):
    """Valid signed 64-bit seeds are accepted."""
    response = app.test_client().get(
        "/api/levels",
        query_string={"seed": seed},
    )

    assert response.status_code == 200
