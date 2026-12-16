"""Results pages: leaderboard, head to head records, match pages and the hand replay viewer"""

from flask import Blueprint, abort, current_app, render_template, request
from bson.objectid import ObjectId
from . import queries
from .replay import DEFAULT_STACK, build_replay

bp = Blueprint(
    "results",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/results-static",
)


def get_db():
    return current_app.config["DB"]


@bp.get("/bots")
def bots():
    presets = get_db().bots.find({"sprite": {"$exists": True}}).sort("name", 1)
    return render_template("results/bots.html", bots=list(presets))


@bp.get("/bots/<bot_id>")
def select_bot(bot_id):
    if not ObjectId.is_valid(bot_id):
        abort(404)
    bot = get_db().bots.find_one({"_id": ObjectId(bot_id)})
    if bot is None:
        abort(404)
    return render_template("results/bot.html", bot=bot)


@bp.get("/leaderboard")
def leaderboard():
    return render_template(
        "results/leaderboard.html",
        rows=queries.leaderboard(get_db()),
        active="leaderboard",
    )


@bp.get("/head-to-head")
def head_to_head():
    return render_template(
        "results/head_to_head.html", **queries.head_to_head(get_db()), active="head_to_head"
    )


@bp.get("/matches")
def matches():
    args = request.args
    data = queries.list_matches(
        get_db(),
        bot=args.get("bot") or None,
        vs=args.get("vs") or None,
        tournament=args.get("tournament") or None,
        page=args.get("page", 1, type=int),
    )
    return render_template("results/matches.html", data=data, active="matches")


@bp.get("/matches/<match_id>")
def match_detail(match_id):
    match = queries.get_match(get_db(), match_id)
    if match is None:
        abort(404)
    return render_template("results/match.html", match=match, active="matches")


@bp.get("/matches/<match_id>/hands/<int:hand_no>")
def replay(match_id, hand_no):
    db = get_db()
    match = queries.get_match(db, match_id)
    hand = queries.get_hand(db, match_id, hand_no)
    if match is None or hand is None:
        abort(404)

    names = {p["bot_id"]: p["name"] for p in match["players"]}
    frames = build_replay(hand, names, current_app.config.get("STARTING_STACK", DEFAULT_STACK))
    numbers = [h["hand_no"] for h in match["hands"]]
    i = numbers.index(hand_no)
    return render_template(
        "results/replay.html",
        match=match,
        hand_no=hand_no,
        frames=frames,
        prev_no=numbers[i - 1] if i > 0 else None,
        next_no=numbers[i + 1] if i + 1 < len(numbers) else None,
        active="matches",
    )
