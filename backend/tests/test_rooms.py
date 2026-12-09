from unittest.mock import MagicMock, patch

import pytest
from pymongo.errors import DuplicateKeyError

from rooms import (
    build_room,
    create_room,
    find_room,
    generate_player_id,
    generate_room_code,
    validate_nickname,
)


def test_room_code_has_six_digits():
    code = generate_room_code()

    assert len(code) == 6
    assert code.isdigit()


def test_player_ids_are_unique():
    assert generate_player_id() != generate_player_id()


def test_valid_nickname():
    assert validate_nickname("Asri") == "Asri"


def test_nickname_removes_whitespace():
    assert validate_nickname("  Asri  ") == "Asri"


@pytest.mark.parametrize("nickname", ["", "   ", None, 123, "a" * 21])
def test_invalid_nickname(nickname):
    with pytest.raises(ValueError):
        validate_nickname(nickname)


def test_build_room():
    room = build_room("Asri", "123456")

    assert room["room_code"] == "123456"
    assert room["status"] == "waiting"
    assert room["current_round"] == 0
    assert len(room["players"]) == 1
    assert room["players"][0]["nickname"] == "Asri"
    assert room["players"][0]["score"] == 0
    assert room["host_id"] == room["players"][0]["player_id"]


def test_create_room():
    collection = MagicMock()

    room = create_room(collection, "Asri")

    collection.create_index.assert_called_once_with("room_code", unique=True)
    collection.insert_one.assert_called_once_with(room)
    assert room["players"][0]["nickname"] == "Asri"


def test_create_room_retries_duplicate_code():
    collection = MagicMock()

    collection.insert_one.side_effect = [
        DuplicateKeyError("Duplicate code"),
        None,
    ]

    with patch(
        "rooms.generate_room_code",
        side_effect=["123456", "654321"],
    ):
        room = create_room(collection, "Asri")

    assert room["room_code"] == "654321"
    assert collection.insert_one.call_count == 2


def test_create_room_fails_after_maximum_retries():
    collection = MagicMock()
    collection.insert_one.side_effect = DuplicateKeyError("Duplicate code")

    with pytest.raises(RuntimeError):
        create_room(collection, "Asri")

    assert collection.insert_one.call_count == 10


def test_find_room():
    collection = MagicMock()
    collection.find_one.return_value = {"room_code": "123456"}

    room = find_room(collection, "123456")

    assert room["room_code"] == "123456"

    collection.find_one.assert_called_once_with(
        {"room_code": "123456"},
        {"_id": 0},
    )
