from flask import Blueprint, current_app, redirect, render_template, request, session, url_for

from .store import DEFAULT_HANDS, MAX_HANDS, MIN_HANDS, TournamentError, create_tournament, recent_tournaments

bp = Blueprint("tournaments", __name__, template_folder="templates")


def get_db():
    return current_app.config["DB"]


@bp.get("/tournaments")
def index():
    db = get_db()
    names = {str(bot["_id"]): bot["name"] for bot in db.bots.find()}
    return render_template("tournaments/list.html", tournaments=recent_tournaments(db), names=names)


@bp.route("/tournaments/new", methods=["GET", "POST"])
def new():
    if "user" not in session:
        return redirect(url_for("login"))
    db = get_db()
    error = None
    if request.method == "POST":
        try:
            create_tournament(
                db,
                request.form.getlist("bot_ids"),
                request.form.get("hands_per_match", DEFAULT_HANDS),
                created_by=session["user"],
            )
        except TournamentError as err:
            error = str(err)
        else:
            return redirect(url_for("tournaments.index"))
    return render_template(
        "tournaments/new.html",
        bots=list(db.bots.find().sort("name", 1)),
        error=error,
        hands=(MIN_HANDS, DEFAULT_HANDS, MAX_HANDS),
    )
