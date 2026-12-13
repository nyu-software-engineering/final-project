import os
from flask import Flask, abort, redirect, render_template, request
from db import add_roommate, create_household, get_db, get_household, list_roommates

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

def create_app(db=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
    # tests pass in a fake db, otherwise use the real one
    if db is None:
        db = get_db()
    app.config["DB"] = db

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/households", methods=["POST"])
    def make_household():
        name = request.form.get("name", "").strip()
        # no name, send them back to the home page
        if name == "":
            return redirect("/")
        household = create_household(app.config["DB"], name)
        return redirect("/h/" + household["slug"])
    
    @app.route("/h/<slug>")
    def household_page(slug):
        household = get_household(app.config["DB"], slug)
        # no household with that code
        if household is None:
            abort(404)
        roommates = list_roommates(app.config["DB"], household["_id"])
        return render_template("household.html", household=household, roommates=roommates, days=DAYS)

    @app.route("/h/<slug>/roommates", methods=["POST"])
    def new_roommate(slug):
        household = get_household(app.config["DB"], slug)
        if household is None:
            abort(404)

        name = request.form.get("name", "").strip()
        # no name, just go back to the household page
        if name == "":
            return redirect("/h/" + slug)
        picked = request.form.getlist("free_days")
        free_days = [day for day in DAYS if day in picked]
        # not allowed to pick no days (don't be a slacker. note this would be fun to demo)
        if free_days == []:
            roommates = list_roommates(app.config["DB"], household["_id"])
            return render_template("household.html", household=household, roommates=roommates, days=DAYS,
                                   error="Pick at least one day you're free."), 400

        add_roommate(app.config["DB"], household["_id"], name, free_days)
        return redirect("/h/" + slug)
    
    @app.route("/join")
    def join():
        # codes are lowercase, and pasting can add extra spaces
        code = request.args.get("code", "").strip().lower()
        household = get_household(app.config["DB"], code)
        # no household with that code, show the home page with a message
        if household is None:
            return render_template("index.html", error="No household found with that code."), 404

        return redirect("/h/" + code)

    return app

if __name__ == "__main__":
    create_app().run(debug=True, port=5000)