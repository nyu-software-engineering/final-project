from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for

from .bots import SLIDERS, BotError, bot_rows, create_bot, get_bot, parse_bot

bp = Blueprint(
    "builder",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/builder-static",
)


def get_db():
    return current_app.config["DB"]


def render_bot_form(form, error=None):
    return render_template("builder/new_bot.html", form=form, error=error, sliders=SLIDERS)


@bp.get("/builder")
def bots():
    return render_template("builder/bots.html", rows=bot_rows(get_db()))


@bp.get("/builder/new")
def new_bot():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_bot_form({})


@bp.post("/builder/new")
def create():
    if "user" not in session:
        return redirect(url_for("login"))
    try:
        bot_id = create_bot(get_db(), parse_bot({**request.form.to_dict(), "owner": session["user"]}))
    except BotError as error:
        return render_bot_form(request.form, str(error)), 400
    return redirect(url_for("builder.bot_detail", bot_id=bot_id))


@bp.get("/builder/<bot_id>")
def bot_detail(bot_id):
    bot = get_bot(get_db(), bot_id)
    if bot is None:
        abort(404)
    return render_template("builder/bot.html", bot=bot, sliders=SLIDERS)
