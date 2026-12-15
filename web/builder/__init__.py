from flask import Blueprint, current_app, render_template

bp = Blueprint("builder", __name__, template_folder="templates")

PENDING = ["queued", "running"]


def get_db():
    return current_app.config["DB"]


def home_counts(db):
    return {
        "bots": db.bots.count_documents({}),
        "matches": db.matches.count_documents({}),
        "pending": db.tournaments.count_documents({"status": {"$in": PENDING}}),
    }


@bp.get("/")
def home():
    return render_template(
        "builder/home.html", counts=home_counts(get_db()), active="home"
    )
