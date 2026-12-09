import secrets
import uuid
from datetime import datetime, timezone


def generate_room_code():
    return str(secrets.randbelow(900000) + 100000)


def generate_player_id():
    return str(uuid.uuid4())


def validate_nickname(nickname):
    if not isinstance(nickname, str):
        raise ValueError("Nickname must be a string.")

    nickname = nickname.strip()

    if not nickname:
        raise ValueError("Nickname cannot be empty.")

    if len(nickname) > 20:
        raise ValueError("Nickname cannot exceed 20 characters.")

    return nickname


def build_room(nickname, room_code):
    nickname = validate_nickname(nickname)
    host_id = generate_player_id()

    return {
        "room_code": room_code,
        "host_id": host_id,
        "status": "waiting",
        "players": [
            {
                "player_id": host_id,
                "nickname": nickname,
                "score": 0,
            }
        ],
        "current_round": 0,
        "created_at": datetime.now(timezone.utc),
    }