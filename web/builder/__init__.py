from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)

from .bots import SLIDERS, BotError, bot_rows, create_bot, get_bot, parse_bot

bp = Blueprint(
    "builder",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/builder-static",
)

PENDING = ["queued", "running"]


def get_db():
    return current_app.config["DB"]


def home_counts(db):
    return {
        "bots": db.bots.count_documents({}),
        "matches": db.matches.count_documents({}),
        "pending": db.tournaments.count_documents({"status": {"$in": PENDING}}),
    }


def render_bot_form(form, error=None):
    return render_template(
        "builder/new_bot.html", form=form, error=error, sliders=SLIDERS, active="build"
    )


@bp.get("/")
def home():
    return render_template(
        "builder/home.html", counts=home_counts(get_db()), active="home"
    )


@bp.get("/bots")
def bots():
    return render_template("builder/bots.html", rows=bot_rows(get_db()), active="bots")


@bp.get("/bots/new")
def new_bot():
    return render_bot_form({})


@bp.post("/bots/new")
def create():
    try:
        bot_id = create_bot(get_db(), parse_bot(request.form))
    except BotError as error:
        return render_bot_form(request.form, str(error)), 400
    return redirect(url_for("builder.bot_detail", bot_id=bot_id))


@bp.get("/bots/<bot_id>")
def bot_detail(bot_id):
    bot = get_bot(get_db(), bot_id)
    if bot is None:
        abort(404)
    return render_template("builder/bot.html", bot=bot, sliders=SLIDERS, active="bots")
