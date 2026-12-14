from datetime import datetime
from math import ceil

from bson import ObjectId

from .replay import card_view, short_id

PER_PAGE = 25
OUTCOME_KEYS = {"win": "wins", "loss": "losses", "draw": "draws"}


def id_variants(value):
    # the contract doesn't say if ids are stored as ObjectId or str, so match both
    if isinstance(value, ObjectId):
        return [value, str(value)]
    if isinstance(value, str) and ObjectId.is_valid(value):
        return [value, ObjectId(value)]
    return [value]


def outcome(chips):
    return "win" if chips > 0 else "loss" if chips < 0 else "draw"


def format_when(value):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value or "-"
    return value.strftime("%b %d, %Y %H:%M") if isinstance(value, datetime) else "-"


def load_bots(db):
    return {
        str(doc["_id"]): {
            "bot_id": str(doc["_id"]),
            "name": doc.get("name") or short_id(doc["_id"]),
            "owner": doc.get("owner", ""),
        }
        for doc in db.bots.find({}, {"name": 1, "owner": 1})
    }


def bot_name(bots, bot_id):
    return bots[str(bot_id)]["name"] if str(bot_id) in bots else short_id(bot_id)


def _record():
    return dict.fromkeys(
        ["wins", "losses", "draws", "matches", "net_chips", "hands_won"], 0
    )


def leaderboard(db):
    bots = load_bots(db)
    ratings = {str(doc["_id"]): doc for doc in db.ratings.find()}
    records = {bot_id: _record() for bot_id in {**bots, **ratings}}

    for match in db.matches.find({}, {"results": 1}):
        for result in match.get("results", []):
            record = records.setdefault(str(result["bot_id"]), _record())
            chips = result.get("net_chips", 0)
            record[OUTCOME_KEYS[outcome(chips)]] += 1
            record["matches"] += 1
            record["net_chips"] += chips
            record["hands_won"] += result.get("hands_won", 0)

    rows = [
        {
            "bot_id": bot_id,
            "name": bot_name(bots, bot_id),
            "owner": bots.get(bot_id, {}).get("owner", ""),
            "elo": round(ratings.get(bot_id, {}).get("elo", 1200)),
            "win_rate": (
                record["wins"] / record["matches"] if record["matches"] else 0.0
            ),
            **record,
        }
        for bot_id, record in records.items()
    ]
    rows.sort(key=lambda row: (-row["elo"], -row["net_chips"], row["name"].lower()))
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank
    return rows


def head_to_head(db):
    cells = {}
    for match in db.matches.find({}, {"results": 1}):
        results = match.get("results", [])
        for mine in results:
            for theirs in results:
                if mine is theirs:
                    continue
                key = (str(mine["bot_id"]), str(theirs["bot_id"]))
                cell = cells.setdefault(
                    key, {"wins": 0, "losses": 0, "draws": 0, "net_chips": 0}
                )
                cell[
                    OUTCOME_KEYS[
                        outcome(mine.get("net_chips", 0) - theirs.get("net_chips", 0))
                    ]
                ] += 1
                cell["net_chips"] += mine.get("net_chips", 0)
    for cell in cells.values():
        cell["edge"] = outcome(cell["wins"] - cell["losses"])
    return {"bots": leaderboard(db), "cells": cells}


def summarize_match(match, bots):
    players = sorted(
        (
            {
                "bot_id": str(r["bot_id"]),
                "name": bot_name(bots, r["bot_id"]),
                "net_chips": r.get("net_chips", 0),
                "hands_won": r.get("hands_won", 0),
                "result": outcome(r.get("net_chips", 0)),
            }
            for r in match.get("results", [])
        ),
        key=lambda p: -p["net_chips"],
    )
    tournament_id = match.get("tournament_id")
    return {
        "match_id": str(match["_id"]),
        "tournament_id": str(tournament_id) if tournament_id else "",
        "when": format_when(match.get("created_at")),
        "hands_played": match.get("hands_played", 0),
        "seed": match.get("seed"),
        "players": players,
        "winner": (
            players[0]["name"] if players and players[0]["net_chips"] > 0 else None
        ),
    }


def list_matches(db, bot=None, vs=None, tournament=None, page=1, per_page=PER_PAGE):
    conditions = [{"bot_ids": {"$in": id_variants(b)}} for b in (bot, vs) if b]
    if tournament:
        conditions.append({"tournament_id": {"$in": id_variants(tournament)}})
    query = {"$and": conditions} if conditions else {}

    total = db.matches.count_documents(query)
    pages = max(1, ceil(total / per_page))
    page = min(max(page, 1), pages)
    bots = load_bots(db)
    cursor = (
        db.matches.find(query)
        .sort("created_at", -1)
        .skip((page - 1) * per_page)
        .limit(per_page)
    )
    return {
        "rows": [summarize_match(m, bots) for m in cursor],
        "page": page,
        "pages": pages,
        "total": total,
        "bot": bot or "",
        "vs": vs or "",
        "tournament": tournament or "",
        "bots": sorted(bots.values(), key=lambda b: b["name"].lower()),
    }


def get_match(db, match_id):
    if not ObjectId.is_valid(match_id):
        return None
    match = db.matches.find_one({"_id": ObjectId(match_id)})
    if match is None:
        return None
    bots = load_bots(db)
    summary = summarize_match(match, bots)
    hands = db.hands.find({"match_id": {"$in": id_variants(match_id)}}).sort(
        "hand_no", 1
    )
    summary["hands"] = [
        {
            "hand_no": h["hand_no"],
            "button": bot_name(bots, h.get("button", "")),
            "board": [card_view(c) for c in h.get("board", [])],
            "winners": [
                {
                    "name": bot_name(bots, w["bot_id"]),
                    "amount": w.get("amount", 0),
                    "hand": w.get("hand"),
                }
                for w in h.get("winners", [])
            ],
        }
        for h in hands
    ]
    return summary


def get_hand(db, match_id, hand_no):
    if not ObjectId.is_valid(match_id):
        return None
    return db.hands.find_one(
        {"match_id": {"$in": id_variants(match_id)}, "hand_no": hand_no}
    )
