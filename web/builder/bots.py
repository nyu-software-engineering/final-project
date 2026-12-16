from datetime import datetime, timezone

from bson import ObjectId

SLIDERS = [
    ("tightness", "plays almost any hand", "plays only premium hands"),
    ("aggression", "checks and calls", "bets and raises"),
    ("bluff", "never bluffs", "bluffs often"),
    ("bet_size", "small bets", "large bets"),
    ("stubbornness", "folds to pressure", "rarely folds once in"),
    ("tilt", "unaffected by losses", "plays looser after big losses"),
    ("position", "ignores seat", "much looser in late position"),
    ("adapt", "ignores opponents", "exploits opponent tendencies"),
]
SLIDER_KEYS = [key for key, _, _ in SLIDERS]
DEFAULT_SLIDER = 0.5
MAX_NAME = 30
START_ELO = 1200


class BotError(ValueError):
    """A bot form that breaks the rules in docs/contracts.md."""


def parse_slider(form, key):
    raw = form.get(key, "")
    if raw == "":
        return DEFAULT_SLIDER
    try:
        value = float(raw)
    except ValueError as error:
        raise BotError(f"{key} must be a number") from error
    if not 0 <= value <= 1:
        raise BotError(f"{key} must be between 0 and 1")
    return value


def parse_bot(form):
    name = form.get("name", "").strip()
    owner = form.get("owner", "").strip()
    if not 1 <= len(name) <= MAX_NAME:
        raise BotError(f"name must be 1-{MAX_NAME} characters")
    if not owner:
        raise BotError("owner is required")
    sliders = {key: parse_slider(form, key) for key in SLIDER_KEYS}
    return {"name": name, "owner": owner, "sliders": sliders}


def create_bot(db, bot):
    if db.bots.find_one({"name": bot["name"], "owner": bot["owner"]}):
        raise BotError("you already have a bot with that name")
    doc = dict(bot, created_at=datetime.now(timezone.utc))
    return str(db.bots.insert_one(doc).inserted_id)


def get_bot(db, bot_id):
    if not ObjectId.is_valid(bot_id):
        return None
    return db.bots.find_one({"_id": ObjectId(bot_id)})


def bot_rows(db):
    ratings = {str(doc["_id"]): doc for doc in db.ratings.find()}
    rows = []
    for bot in db.bots.find({"owner": {"$ne": None}}).sort("name", 1):
        rating = ratings.get(str(bot["_id"]), {})
        rows.append(
            {
                "id": str(bot["_id"]),
                "name": bot.get("name", ""),
                "owner": bot.get("owner", ""),
                "elo": round(rating.get("elo", START_ELO)),
                "matches": rating.get("matches_played", 0),
            }
        )
    return rows
